Created: 2026 December 3

```yaml
prompt_info:
  id: "prompt-12dc7ae4"
  task_type: "code_generation"
  source_ref: "change-12dc7ae4"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-03"
  iteration: 1
  coupled_docs:
    change_ref: "change-12dc7ae4"
    change_iteration: 1

context:
  purpose: >
    Web GUI work item 1b: the GUI server, its security, the start command,
    the plugin loader, live updates and the page shell, with no screens
    yet. Screens are added as plugins from work item 1c on. Remediates
    issue-12dc7ae4.
  integration: >
    Read first: dev/design/design-7d400678-web-gui.md v1.2 §3.0 to §6.0,
    §9.2, §11.0, §13.0, §14.0; dev/requirements/requirements-7d400678-web-gui.md
    CON-02 to CON-04, FR-01, FR-02, NFR-01, NFR-07, NFR-09; the shell parts
    of dev/mockups/webui-prototype.html (title bar, sidebar, layout switch,
    over/under and side-by-side layouts, divider, chat toggle, theme) for
    appearance only — not its simulated data or screens.
    Existing code, at main 7ca7d7d: ai/core/src/ holds manifest.py
    (locate_manifest(), load_manifest(); Manifest.name, .version) and five
    other shared modules; ai/core/README.md §2.0 rules. ai/engine/mcp/server.py
    _state_dir_from_config(config: Path) -> str (:86-93: loop.state_dir from
    ai/config.yaml, else 'ai/state'; any exception gives the default) is
    used by _validate_project. ai/webui/ holds Overwatch (src/overwatch.py,
    not changed) and requirements.txt (pyyaml). ai/engine/config.template.yaml
    is the configuration template seeded into projects. tests/webui/
    holds test_overwatch.py; tests/engine/conftest.py shows how tests add
    source folders to sys.path. A project has ai/workspace/ (downstream
    layout); the framework repository has none (CON-03).
  knowledge_references:
    - "dev/change/change-12dc7ae4-webui-server-shell.md (scope A to H)"
    - "dev/issue/issue-12dc7ae4-webui-server-shell.md"
    - "dev/design/design-7d400678-web-gui.md v1.2"
    - "dev/requirements/requirements-7d400678-web-gui.md v1.0"
    - "dev/mockups/webui-prototype.html (appearance of the shell only)"
    - "ai/core/README.md; CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: create and change only those in deliverable.files. Do not change Overwatch, the orchestrator, approve.py, the checkers, bin/ scripts or any module in ai/core/src/ other than adding paths.py."
    - "Dependencies: aiohttp is the only new package (ai/webui/requirements.txt: 'aiohttp>=3.9,<4' and 'pyyaml'). No pytest plugin (no pytest-aiohttp, no pytest-asyncio): tests use aiohttp.test_utils.TestServer and TestClient inside asyncio.run or a small helper. Front end: plain JavaScript ES modules and CSS, no build step, no external library, no CDN, no inline script or style attribute that the CSP of FR-04 would block."
    - "ai/core/ imports no other component (ai/core/README.md §2.0). ai/webui/ may import ai/core/src/; it must not import ai/engine/."
    - "No screen, no placeholder for a later screen or card, no endpoint beyond FR-03 to FR-06 (operator decision 2026-12-03)."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit governance.md, manifest.yaml, the templates, dev/design/, dev/requirements/, README files other than the new ai/webui/src/plugins/README.md, or dev/task.md."
    - "Amendment 1 (operator approval 2026-12-03): in tests/engine/test_runtime_hygiene.py, test_core_imports_no_engine_or_webui_module (change-3ea20c48 T1), replace 'assert len(names) == 6' by an assertion that the six modules moved by change-3ea20c48 (providers.py, mcp_client.py, manifest.py, stages.py, parser.py, scope.py) are among the parsed files; the import-rule assertion stays unchanged and so covers paths.py. No other change to that file."
    - "Do not fix anything outside FR-01 to FR-10, even if you notice it. Record such observations in report §6.0 in one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history. ai/webui/start is committed with the executable bit."
    - "Stop condition: if an FR conflicts with existing code, tests or the design, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Ten requirements, FR-01 to FR-10, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A, paths) Create ai/core/src/paths.py with state_dir_rel(config_path) -> str, returning loop.state_dir from the YAML file if it is a non-empty string, else 'ai/state', with exactly the semantics of engine-mcp's _state_dir_from_config today (any exception reading or parsing gives the default), and state_dir(project_root) -> Path, the absolute folder for <project_root>/ai/config.yaml. In engine-mcp, _state_dir_from_config keeps its name and signature and returns paths.state_dir_rel(config); server.py adds ai/core/src (from its own location, ../../core/src) to sys.path as orchestrator.py does. Comment: change-12dc7ae4."
      - "FR-02 (B, project) ai/webui/src/server.py: the project root is three levels above server.py (<root>/ai/webui/src/server.py; CON-02). Before serving, refuse with exit 1 and one line naming the reason: no <root>/ai/workspace/ directory ('not a downstream project (CON-03)'); no governance model (the ManifestError text of locate_manifest/load_manifest). Configuration: webui.port in ai/config.yaml, default 8731, must be an integer from 1024 to 65535, else exit 1 'configuration error (ai/config.yaml): webui.port: ...'. A missing ai/config.yaml means defaults."
      - "FR-03 (B, serving) create_app(project_root, token, port) returns the aiohttp application, so tests can build it without main(). main(): bind host is the constant HOST = '127.0.0.1' (CON-04); the port is webui.port, or the next free port above it when taken (try up to 20; a test helper may inject the port probe); print 'AI-G&O web GUI: http://127.0.0.1:<port>/?t=<token>' and 'Stop with Ctrl-C'; open that address with webbrowser unless --no-browser is given; run until Ctrl-C, then exit 0. The token is secrets.token_urlsafe(32), held only in memory. Routes: GET / (the shell page, ai/webui/static/index.html with the token inserted into <meta name=\"aigo-token\" content=\"...\">); GET /static/<file> (files of ai/webui/static/ only); GET /plugins/<id>/<file> (FR-05); GET /api/shell; GET /api/events (FR-06); plugin routes (FR-05). GET /api/shell returns {project: <root folder name>, model: {name, version}, address: 'http://127.0.0.1:<port>/', screens: [{id, label, order, screen: '/plugins/<id>/<screen file>'}] sorted by order then id}. Errors follow design §5.1: JSON {error, field?} with a 4xx or 5xx status."
      - "FR-04 (C, security; design §6.0 v1.2) An aiohttp middleware applied to every request, plugin routes included: (1) Host must be exactly '127.0.0.1:<port>' or 'localhost:<port>', else 403. (2) GET /?t=<token>: a matching token (hmac.compare_digest) sets cookie aigo_token=<token> (HttpOnly, SameSite=Strict, Path=/, no Max-Age) and redirects 302 to /; a wrong token gives 401 without a cookie. (3) Every other request needs the cookie with the token, else 401 (a short text for /, JSON for /api/). (4) Every POST also needs header X-AIGO-Token equal to the token and an Origin header equal to 'http://' + the request's Host, else 403; a POST without Origin is refused. (5) No response carries an Access-Control-* header; OPTIONS gets 405. (6) Every response carries Content-Security-Policy \"default-src 'self'; frame-ancestors 'none'\" and X-Content-Type-Options nosniff. A server restart creates a new token, so old cookies give 401."
      - "FR-05 (D, plugins; design §11.0) ai/webui/src/plugins.py loads every subfolder of ai/webui/src/plugins/ that holds plugin.yaml (fields: id, label, order, screen, routes optional, help optional and ignored in 1b). Rules: id equals the folder name and matches ^[a-z][a-z0-9-]*$; label is a non-empty string; order is an integer; screen names a .js file in the folder; routes, if set, names a .py file in the folder that defines register(app, ctx). An invalid plugin or two plugins with one id stop the start with exit 1 and one line naming the folder and the field. Routes: each plugin with routes gets an aiohttp sub-application mounted at /api/<id>/, and register(subapp, ctx) adds routes to it, so a plugin cannot add routes elsewhere; the FR-04 middleware covers them. Static: GET /plugins/<id>/<file> serves only .js and .css files directly inside that plugin's folder (no subpaths, no '..'). ctx is a small object with project_root (Path), ai_dir (Path), state_dir() (FR-01), manifest() (loads the manifest), write_lock (one asyncio.Lock per process; design §3.2) and publish(event_type, data) (FR-06). ai/webui/src/plugins/ holds only README.md (what a plugin is, the plugin.yaml fields, the rules above) in 1b. load_plugins(folder) takes the folder as a parameter so tests can use fixture plugins."
      - "FR-06 (E, live updates; design §5.3, §3.2 v1.2) GET /api/events is a text/event-stream response. A poller task started with the application checks, about once a second, the modification time and size of every file under the watched areas: ai/workspace/ ('workspace'), ai/task.md ('tasks'), the state folder of FR-01 ('engine'), ai/config.yaml ('config'), ai/chat/ ('chat'); a missing area is skipped. When files in one or more areas changed, created or disappeared, every connected client receives one event 'event: state' with data {\"areas\": [...]} (sorted, each area once per poll). publish(event_type, data) sends any typed event to all clients. A comment line ': keep-alive' is sent every 15 seconds. Each client has a bounded queue (100 events); a client whose queue is full or whose connection closed is dropped without affecting others. The poller stops with the application."
      - "FR-07 (F, shell; FR-01-01 to FR-01-06, FR-01-09) ai/webui/static/index.html, app.js (ES module) and app.css, following the prototype's appearance. Title bar: left 'AI-G&O', the model name and version, the project name; right the address and, furthest right, the layout switch. Sidebar: the screens of /api/shell in order; selecting one loads its module with import() and calls its render(api) export, where api = {element (the context panel), get(path) and post(path, body) (JSON; post sends X-AIGO-Token read from the meta tag), on(eventType, callback) (SSE events)}; with no screens the context panel says 'No screens installed.'. Layouts: over/under (upper region sidebar and context panel, lower region chat; default 40 % / 60 %; draggable divider) and side by side (chat panel right of the context panel); the layout switch toggles them; a button hides and shows the chat region. The chat region holds only its heading 'Chat' in 1b. Layout, split and chat visibility are remembered in localStorage inside try/catch; without storage the defaults apply. Theme: CSS light-dark() and color-scheme following the system. One EventSource to /api/events; on 'state' the active screen's on('state') callbacks run. No inline script or inline style attribute (CSP)."
      - "FR-08 (G, start command; FR-02-01) ai/webui/start, bash 3.2 compatible, executable: resolves its own location, so it works from any directory; chooses the interpreter: environment variable AIGO_PYTHON if set; else webui.python from <root>/ai/config.yaml read with a small awk rule (the value of 'python:' inside the top-level 'webui:' block, quotes removed, a leading '~/' expanded to $HOME/); else python3; then exec \"$PY\" \"<root>/ai/webui/src/server.py\" \"$@\". If the interpreter cannot import aiohttp, server.py prints 'aiohttp is not installed for <sys.executable>; install ai/webui/requirements.txt' and exits 1."
      - "FR-09 (H, configuration) ai/engine/config.template.yaml gains a commented block: '# webui:' / '#   port: 8731' / '#   python: \"~/.venvs/ael/bin/python\"   # optional; else AIGO_PYTHON or python3' with one comment line naming design-7d400678 §9.2. ai/webui/requirements.txt: aiohttp>=3.9,<4 and pyyaml."
      - "FR-10 (tests) Add the cases under testing.unit_tests. Docstrings name change-12dc7ae4."
    technical:
      language: "Python; JavaScript (ES modules); CSS; bash"
      version: "Python 3.11+; bash 3.2+; current Safari, Chrome and Firefox"
      standards:
        - "PEP 8; type hints on public functions; docstrings in the style of ai/core/src/"
        - "Comments referencing change-12dc7ae4 and the design section at each security measure"

design:
  architecture: "One asyncio process per project (design §3.2): aiohttp application with a security middleware, static routes, /api/shell, /api/events with a poller task, and one sub-application per plugin with routes."
  components:
    - name: "security middleware"
      type: "function"
      purpose: "Host, token cookie, request token, Origin, CORS, CSP rules of design §6.0 v1.2"
      interface:
        inputs: [{ name: "request", type: "aiohttp.web.Request", description: "every request" }]
        outputs: { type: "aiohttp.web.StreamResponse", description: "handler response with headers, or 302/401/403/405" }
        raises: []
      logic: ["Host check", "token exchange on /?t=", "cookie check", "POST header and Origin check", "OPTIONS 405", "response headers"]
    - name: "load_plugins"
      type: "function"
      purpose: "Read and validate plugin folders; build the screen registry"
      interface:
        inputs: [{ name: "folder", type: "Path", description: "plugins folder" }]
        outputs: { type: "list[Plugin]", description: "valid plugins sorted by order, id" }
        raises: ["PluginError naming folder and field"]
      logic: ["read plugin.yaml", "validate fields", "reject duplicates", "import routes.py by file path"]
    - name: "event hub and poller"
      type: "class"
      purpose: "SSE clients and the one-second file poll"
      interface:
        inputs: [{ name: "areas", type: "dict[str, Path]", description: "area name to file or folder" }]
        outputs: { type: "None", description: "events to client queues" }
        raises: []
      logic: ["snapshot (mtime, size) per file", "diff per poll", "one state event per poll", "bounded queues", "keep-alive"]
    - name: "paths"
      type: "module"
      purpose: "State folder rule shared by engine-mcp and the GUI"
      interface:
        inputs: [{ name: "config_path or project_root", type: "Path", description: "ai/config.yaml or the project root" }]
        outputs: { type: "str or Path", description: "relative or absolute state folder" }
        raises: []
      logic: ["loop.state_dir if a non-empty string", "else ai/state", "any exception gives the default"]
  dependencies:
    internal: ["ai/core/src/manifest.py", "ai/core/src/paths.py"]
    external: ["aiohttp", "yaml", "secrets", "hmac", "webbrowser", "asyncio"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-04 1): GET /api/shell with a valid cookie and Host 'evil.example:<port>', '127.0.0.1:<other port>', missing Host; and with '127.0.0.1:<port>' and 'localhost:<port>'", expected: "403 for the first three; 200 for the last two" }
    - { scenario: "T2 (FR-04 2): GET /?t=<token> and GET /?t=wrong", expected: "302 to / with Set-Cookie aigo_token, HttpOnly, SameSite=Strict, Path=/; 401 without Set-Cookie" }
    - { scenario: "T3 (FR-04 3): GET /, /static/app.js and /api/shell without cookie and with a cookie holding another token; then with the right cookie", expected: "401 each; 200 each" }
    - { scenario: "T4 (FR-04 4): POST to a fixture plugin route with cookie and: no X-AIGO-Token; a wrong one; the right one and Origin 'http://evil.example'; the right one and no Origin; the right one and Origin 'http://127.0.0.1:<port>'", expected: "403, 403, 403, 403, 200" }
    - { scenario: "T5 (FR-04 5, 6): responses of T1 to T4 and OPTIONS /api/shell", expected: "no header starting with Access-Control-; OPTIONS 405; every response has the CSP and nosniff headers" }
    - { scenario: "T6 (FR-03): HOST constant; port selection with an injected probe reporting 8731 and 8732 taken; --no-browser does not call webbrowser.open (patched)", expected: "HOST == '127.0.0.1'; port 8733 chosen; webbrowser.open not called" }
    - { scenario: "T7 (FR-02, FR-03): /api/shell on a fixture project with the repository's governance model linked and two fixture plugins with orders 20 and 10", expected: "project = folder name; model name and version from the manifest; address with the port; screens in order 10, 20 with /plugins/<id>/<file> paths" }
    - { scenario: "T8 (FR-02): start checks on a folder without ai/workspace/, a project without a governance model, and webui.port values 80, 'x', 70000", expected: "exit 1 with the stated one-line messages; no server started" }
    - { scenario: "T9 (FR-05): fixture plugins: valid with routes; id differing from the folder; id 'Bad_Id'; missing screen file; routes file without register; two folders with one id", expected: "the valid one loads, its route answers under /api/<id>/ only; each invalid case raises PluginError naming the folder and the field" }
    - { scenario: "T10 (FR-05): GET /plugins/<id>/screen.js, /plugins/<id>/plugin.yaml, /plugins/<id>/routes.py, /plugins/<id>/../<other>/screen.js, /plugins/<id>/sub/x.js", expected: "200 with a JavaScript content type for the first; 404 for the others" }
    - { scenario: "T11 (FR-06): connect to /api/events; create a file under ai/workspace/, then change ai/config.yaml, then create a file in the configured state folder", expected: "within 3 s each, one 'state' event with areas ['workspace'], ['config'], ['engine'] respectively" }
    - { scenario: "T12 (FR-06): publish('toast', {...}) with two clients, one of them closed; and a client whose queue is full", expected: "the open client receives the event; no exception; the closed and the full client are dropped" }
    - { scenario: "T13 (FR-01): state_dir_rel for: no file; loop.state_dir 'ai/runtime'; empty string; a list; unparsable YAML; state_dir(project_root) for 'ai/runtime'", expected: "'ai/state', 'ai/runtime', 'ai/state', 'ai/state', 'ai/state'; <root>/ai/runtime; existing engine-mcp tests unchanged and passing" }
    - { scenario: "T14 (FR-07): static checks of ai/webui/static/: index.html has no inline <script> body and no style= attribute, loads app.js as type=module and app.css, has the aigo-token meta tag; app.js and app.css reference no http:// or https:// URL", expected: "all hold" }
    - { scenario: "T15 (FR-08): bash -n ai/webui/start; the file is executable; run with AIGO_PYTHON pointing to a stub script that prints its arguments, from another working directory, with '--no-browser'; and without AIGO_PYTHON with a fixture ai/config.yaml giving webui.python '~/x/python' and a stub at $HOME/x/python (HOME pointed to a temporary folder)", expected: "syntax ok; executable; the stub receives <root>/ai/webui/src/server.py and --no-browser; the second run uses $HOME/x/python" }
    - { scenario: "T16 (ai/core rule): parse ai/core/src/paths.py with ast", expected: "imports no module of ai/engine/ or ai/webui/" }
  edge_cases:
    - "Use tmp_path; no network; bind test servers to 127.0.0.1 with port 0 or TestServer's own port, and send the matching Host header explicitly."
    - "Fixture plugins live under tests/webui/fixtures/ or are written to tmp_path; ai/webui/src/plugins/ holds only README.md."
    - "Poll waits in T11 use a timeout, not a fixed sleep longer than needed."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: python3 -m pytest tests/engine tests/webui tests/core -q; no new failures; all new tests pass; both checkers unchanged on dev/; bash -n ai/webui/start."
    - "Manual smoke (record in the report): build a temporary downstream project (ai/workspace/, the repository's ai/governance/ and ai/webui/ and ai/core/ linked or copied), run ai/webui/start --no-browser in the background, request the printed address with curl (302 and cookie), then /api/shell with the cookie and Host header; stop it with SIGINT; exit 0."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) Host check removed: T1 fails; (M2) SameSite removed from the cookie: T2 fails; (M3) cookie check skipped for /static/: T3 fails; (M4) X-AIGO-Token check removed: T4 fails; (M5) Origin check accepts a missing Origin: T4 fails; (M6) CSP header removed: T5 fails; (M7) HOST '0.0.0.0': T6 fails; (M8) plugin id pattern check removed: T9 fails; (M9) plugin static allows any file type: T10 fails; (M10) state folder not watched: T11 fails; (M11) state_dir_rel returns the raw value for a non-string: T13 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-12dc7ae4-webui-server-shell.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; feat(webui) for the GUI, refactor(core) or feat(core) for paths.py and engine-mcp, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/paths.py", content: "new (FR-01)" }
    - { path: "ai/engine/mcp/server.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/server.py", content: "new (FR-02, FR-03, FR-08 message)" }
    - { path: "ai/webui/src/security.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/plugins.py", content: "new (FR-05)" }
    - { path: "ai/webui/src/events.py", content: "new (FR-06)" }
    - { path: "ai/webui/src/plugins/README.md", content: "new (FR-05)" }
    - { path: "ai/webui/static/index.html, app.js, app.css", content: "new (FR-07)" }
    - { path: "ai/webui/start", content: "new, executable (FR-08)" }
    - { path: "ai/engine/config.template.yaml", content: "modified (FR-09)" }
    - { path: "ai/webui/requirements.txt", content: "modified (FR-09)" }
    - { path: "tests/webui/ (new test modules and fixtures), tests/core/test_paths.py, a conftest adding ai/core/src and ai/webui/src to sys.path where needed", content: "new (FR-10)" }
    - path: "dev/reports/report-12dc7ae4-webui-server-shell.md"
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
        names, mutation results M1 to M11, manual smoke); 4.0 Governance
        checks (both checkers on dev/ before and after); 5.0 Deviations from
        this prompt (or 'None'); 6.0 Observations (pre-existing defects
        noticed in passing, one line each, not fixed) and open points for
        the planner, including what the operator should check in the
        browser; 7.0 Session branch, starting commit and commit hashes.

success_criteria:
  - "FR-01 to FR-10 implemented as specified; all new tests present and passing"
  - "Mutations M1 to M11 fail their named tests"
  - "Full suite: no failures beyond the recorded baseline; existing engine-mcp tests pass unchanged"
  - "Both checkers on dev/ unchanged from the baseline; bash -n passes"
  - "Manual smoke recorded"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and commit hashes"

notes: "Amendment 1 (operator approval 2026-12-03): the first session (branch claude/adoring-cannon-9xd8wf, report-12dc7ae4 v1.0) implemented FR-01 to FR-10 and stopped because change-3ea20c48 T1 counts exactly six modules in ai/core/src/. Resume on that branch: keep its commits; make only the amendment 1 test change; re-run the full suite and M11; add a version row to the report and update §1.0, §3.0 and §5.0 (deviations 2 to 6 of report v1.0 §5.0 were accepted by the operator on 2026-12-03); then close this prompt. The planner reviews the session branch; the operator then checks the shell in a browser in a downstream project (layouts, divider, chat toggle, theme) before merging fast-forward only. The planner updates ai/webui/ documentation and ai/core/README.md after review. A verification audit by an independent session follows (governance P02.10.1). Work item 1c (read-only Dashboard and Work items, read-only engine_control.py) follows."
```

Copyright (c) 2026 William Watson. MIT License.
