Created: 2026 December 4

```yaml
prompt_info:
  id: "prompt-e534ddb0"
  task_type: "code_generation"
  source_ref: "change-e534ddb0"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-04"
  iteration: 1
  coupled_docs:
    change_ref: "change-e534ddb0"
    change_iteration: 1

context:
  purpose: >
    Web GUI work item 2b1: the planner chat core and the chat region —
    streaming replies, sessions, the context block, read-only tools, the
    planner profile and the planner model binding. The planner reads; it
    never writes, runs commands or approves (CON-08, CON-09). Remediates
    issue-e534ddb0.
  integration: >
    Read first: dev/design/design-7d400678-web-gui.md v1.6 §5.1 to §5.3,
    §6.0, §8.0, §9.1, §9.2, §10.4, §14.0; dev/requirements/
    requirements-7d400678-web-gui.md FR-01-04 to FR-01-06, FR-03 (the
    parts named here), CON-08, CON-09, NFR-02, NFR-05, NFR-06, NFR-09; the
    chat region of dev/mockups/webui-prototype.html for appearance (session
    list beside the conversation, as in the oMLX chat).
    Existing code at main f252a56.
    ai/core/src/providers.py: ProviderError, ToolCall, Completion (text,
    tool_calls, finish_reason, usage, reasoning_content),
    OpenAICompatProvider (complete :157-164 with stream False, normalise,
    redact :151-155), AnthropicProvider (complete :372-), make_provider
    (:558), build_role_bindings (:603-660; shows how providers: and the
    legacy omlx: block resolve), query_omlx_context_window (:96).
    ai/core/src/mcp_client.py: MCPClient(servers, timeout_seconds) with
    connect, get_openai_tools(readonly=True), call_tool, close.
    ai/engine/src/orchestrator.py :730-750 substitutes '{PROJECT_ROOT}' in
    mcp_servers command and args (engine code: do not import; reproduce
    the rule). ai/core/src/manifest.py: Manifest.model_dir, documents
    (template paths). ai/webui/src/: server.py create_app (routes,
    EventHub, plugins), events.py (publish(event_type, data), areas
    including 'chat'), security.py (every POST needs token and Origin),
    services/items.py (items, item: current_stage, next_action),
    plugins.py (PluginContext). ai/webui/static/: index.html, app.js (the
    chat region element with heading 'Chat', layouts, EventSource,
    dispatch of typed events), app.css. ai/governance/software-engineering/
    planner-profile.yaml (approved by the operator 2026-12-04; name,
    sampling, prompt) is already in the repository. Guides:
    ai/governance/software-engineering/doc/*.md, ai/engine/doc/*.md.
    Tests that must keep passing unchanged include
    tests/webui/test_webui_screens.py test_t10_routes (screen registry is
    exactly dashboard, items, docs: the chat is part of the shell, not a
    screen plugin) and test_t13_static_checks, and
    tests/webui/test_webui_server.py T14 (index.html has no inline script
    and loads app.js as a module).
  knowledge_references:
    - "dev/change/change-e534ddb0-webui-planner-chat.md (scope A to E)"
    - "dev/issue/issue-e534ddb0-webui-planner-chat.md"
    - "dev/design/design-7d400678-web-gui.md v1.6"
    - "dev/requirements/requirements-7d400678-web-gui.md v1.0"
    - "ai/governance/software-engineering/planner-profile.yaml"
    - "ai/core/README.md; ai/webui/src/plugins/README.md; CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). Network only for package installation; no request to any model or external API, in tests or otherwise."
    - "Files: create and change only those in deliverable.files. Do not change planner-profile.yaml, governance.md, manifest.yaml, the orchestrator, approve.py, the checkers, stages.py, manifest.py, mcp_client.py, the existing screen plugins or Overwatch."
    - "providers.py: only add (stream(), a StreamEvent type, small helpers); complete(), normalise() and every existing behaviour stay unchanged; the engine suite passes unchanged."
    - "ai/core/ imports no other component; ai/webui/ may import ai/core/src/ and must not import ai/engine/."
    - "No write tool is ever offered to the model, and the tool dispatcher refuses any tool name that is not in the offered read-only set at call time (CON-09). No command is run on behalf of the model."
    - "No API key or secret in session files, responses, events or logs (NFR-02); provider error text passes through the provider's redact()."
    - "Front end: plain JavaScript ES modules and CSS; no external library; text set with textContent or element creation, never innerHTML; no inline script or style attribute."
    - "No new dependency (openai, mcp, pyyaml, aiohttp are installed)."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit dev/design/, dev/requirements/, any README file (including ai/core/README.md) or dev/task.md."
    - "Do not fix anything outside FR-01 to FR-12, even if you notice it. Record such observations in report §6.0, one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if an FR conflicts with existing code, tests or the design, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Twelve requirements, FR-01 to FR-12, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A, streaming) providers.py: a StreamEvent dataclass (kind: 'text', 'reasoning', 'tool_call' or 'done'; text; tool_call: ToolCall or None; finish_reason; usage; stats) and OpenAICompatProvider.stream(model, messages, tools, sampling=None, max_tokens=None), an async iterator that requests stream=True (with stream_options include_usage) and yields text deltas, reasoning deltas (delta.reasoning_content when present), one tool_call event per completed tool call (arguments assembled across deltas by index, ids as complete() would produce), and a final done event with finish_reason, usage and stats {prompt_tokens, completion_tokens, duration_s, tokens_per_s}. sampling keys temperature, top_p, presence_penalty, frequency_penalty, max_tokens pass to the request; other keys are ignored. Errors raise ProviderError with redacted text. AnthropicProvider.stream raises ProviderError('streaming is not supported for kind anthropic'). Comment: change-e534ddb0."
      - "FR-02 (B, profiles) ai/webui/src/chat/profiles.py: planner_profile(manifest) reads <model_dir>/planner-profile.yaml: name (non-empty string), prompt (string) or prompt_file (a file inside the model folder), sampling (mapping of the keys of FR-01 to numbers; optional); errors raise ProfileError naming the file and field; a missing file means no planner profile. profiles(manifest) returns [System Default (no system prompt, no sampling), the planner profile if present (read_only true)]. The default profile of new sessions is the planner profile, else System Default."
      - "FR-03 (C, binding and models) ai/webui/src/chat/binding.py: the planner binding is webui.planner {provider, model} from ai/config.yaml, resolved like build_role_bindings resolves a provider name (providers: or the legacy omlx: block); without webui.planner, the legacy omlx: block with omlx.default_model when present; otherwise none, and the chat says 'No planner model configured (webui.planner in ai/config.yaml).'. models() lists, per configured provider, its models from GET <base_url>/models through the provider's client, the configured planner model always included; a provider that fails (no key, unreachable) is listed with its redacted error and no models; anthropic providers are listed as not usable (FR-03-02). Configuration errors are reported in the chat, not by stopping the server. Results cached for 60 s."
      - "FR-04 (C, atomic write) ai/core/src/atomic.py: write_atomic(path, data: str | bytes) writes a temporary file in the target directory (tempfile.mkstemp, prefix '.' + name + '.', suffix '.tmp'), sets the mode of an existing regular target or 0o666 & ~umask, then os.replace; removes the temporary file on any exception. Used by the session index (FR-05). The engine's own helpers are unchanged."
      - "FR-05 (C, sessions; NFR-05) ai/webui/src/chat/sessions.py: sessions live in <project>/ai/chat/sessions/ (created on first write): <id>.jsonl with one JSON event per line, appended and flushed with os.fsync, never rewritten; index.json written with write_atomic. Ids: 'project' (always listed, created on first use), 'item-<uuid>' (one per work item), 'new-<8 hex>'. Index entry: id, kind (project, item, new), uuid, title, profile, model ({provider, model}), created, last_use, messages (count of user and assistant messages). Events: {type: message, role: user|assistant|tool, content, reasoning, tool_calls, tool_call_id, name, stats, model, profile, time} and {type: error, text, time}. Reading skips a line that does not parse as JSON (a truncated last line after a crash) and reports it once in the session's warnings. An index that is missing or invalid is rebuilt from the session files."
      - "FR-06 (C, context; design §8.2) ai/webui/src/chat/context.py builds the request messages: the profile's system prompt (none for System Default); a second system message with the context block built without a model call: governance model name and version, ai/context.md if present (first 8000 characters), and for an item session the item's current stage, next action, missing entries and document paths from services/items; then the session's messages. Size: tokens estimated as characters / 4; the window is context.model_context_windows[<model>] from ai/config.yaml, else query_omlx_context_window for an omlx provider, else 32768. When the estimate exceeds 80 % of the window, the oldest messages are replaced, oldest first, by one line each ('<role> <time>: <first sentence>'), never the last user message. The estimate and the window are returned for the context indicator."
      - "FR-07 (C, tools; FR-03-10, CON-09) ai/webui/src/chat/tools.py: MCP: one MCPClient per GUI process, created on first use from ai/config.yaml mcp_servers with '{PROJECT_ROOT}' substituted in command and args as the engine does, connected lazily and closed with the application; only get_openai_tools(readonly=True) is offered. GUI tools: work_status (optional uuid; one item or all open items in the shape of services/items), read_template (kind; the template file of manifest.documents), read_guide (name; one .md file by exact name from ai/governance/<model>/doc/ or ai/engine/doc/; the tool description lists the available names). At call time a tool name not in the offered set is refused with a tool error. Tool results are truncated to 20000 characters. A reply uses at most 8 tool rounds; after that the model is asked for a final answer without tools. When mcp_servers is absent or fails to connect, only the GUI tools are offered and the failure is shown once in the chat."
      - "FR-08 (C, runner) ai/webui/src/chat/runner.py runs one reply: appends the user message; loops: stream (FR-01) with the built messages and tools, publishing chat.delta {session, reply, kind, text | tool_call} for each event; executes tool calls (FR-07) and appends assistant and tool messages; ends with the assistant message including reasoning and stats; publishes chat.message {session, reply}. A provider error or exception appends an error event with redacted text and publishes chat.message. One reply per session at a time."
      - "FR-09 (D, routes) In server.py (the chat is part of the shell, not a screen plugin), under /api/chat/: GET sessions (index entries sorted by last_use, newest first; query q filters by title or uuid); POST sessions {kind: 'item', uuid} (returns the existing item session or creates it; 404 for an unknown work item) or {kind: 'new'}; GET sessions/{id} (entry, events, warnings, and for item sessions the status line {current_stage, next_action} from services/items, computed without a model call; FR-03-04); POST sessions/{id}/messages {content, model?, profile?} (202 {reply}; 409 while a reply runs; 400 for empty content; model must be one of models(), profile one of profiles()); GET models; GET profiles; GET context?session=<id>&model=<provider/model> (estimate and window). Errors follow design §5.1. Services run in threads or as tasks so the poller is not blocked; the event types chat.delta and chat.message go through the existing hub."
      - "FR-10 (E, chat region; FR-01-04 to FR-01-06 unchanged) ai/webui/static/chat.js, used by app.js: in the chat region, a session list (collapsible, beside the conversation) with search, title, last use and message count, the project session first, and a button 'New session'; the conversation header with the session title and, for an item session, the status line; messages: user and assistant text rendered by a small built-in renderer (paragraphs, fenced code blocks, inline code, bold, bullet lists; DOM elements only), reasoning in a collapsed details element, tool calls collapsed with name, arguments and a truncated result, statistics in a muted line, error events as notices; the composer: a text area (Enter sends, Shift+Enter inserts a line break), Send, a model picker grouped by provider (unusable providers disabled with their reason), a profile picker (System Default, planner profile), and a context indicator '<estimate> / <window> tokens'. Streaming deltas update the reply in place; chat.message reloads the session. Layout, divider and chat toggle of the shell keep working."
      - "FR-11 (configuration) ai/engine/config.template.yaml: under the commented webui: block of change-12dc7ae4, a commented line '#   planner: { provider: omlx, model: \"<model>\" }   # default planner model (design-7d400678 §9.2)'."
      - "FR-12 (tests) Add the cases under testing.unit_tests. Docstrings name change-e534ddb0."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards:
        - "PEP 8; type hints on public functions; docstrings in the style of ai/core/src/"
        - "Comments referencing change-e534ddb0 at each change site"

design:
  architecture: "Chat package ai/webui/src/chat/ (profiles, binding, sessions, context, tools, runner) over ai/core/ (providers.stream, mcp_client, manifest, atomic); routes in the server; front end module static/chat.js in the shell's chat region; live updates through the existing event hub."
  components:
    - name: "OpenAICompatProvider.stream"
      type: "function"
      purpose: "Streamed completion with reasoning, tool calls and statistics"
      interface:
        inputs: [{ name: "model, messages, tools, sampling, max_tokens", type: "str, list, list|None, dict|None, int|None", description: "request" }]
        outputs: { type: "AsyncIterator[StreamEvent]", description: "text, reasoning, tool_call, done" }
        raises: ["ProviderError (redacted)"]
      logic: ["stream=True with usage", "assemble tool calls by index", "stats at done"]
    - name: "runner"
      type: "module"
      purpose: "One planner reply with read-only tool rounds"
      interface:
        inputs: [{ name: "session, content, model, profile", type: "str, str, str, str", description: "request" }]
        outputs: { type: "None", description: "events in the session file and on the hub" }
        raises: []
      logic: ["append user", "stream", "tool rounds up to 8", "append assistant", "publish"]
  dependencies:
    internal: ["providers", "mcp_client", "manifest", "atomic", "services.items", "events"]
    external: ["openai", "mcp", "yaml", "aiohttp"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): stream() against a stub AsyncOpenAI client yielding recorded chunks: text deltas, reasoning_content deltas, a tool call split across three chunks, a usage chunk", expected: "events in order; one tool_call with the assembled arguments; done with finish_reason, usage and stats; complete() and the provider tests unchanged" }
    - { scenario: "T2 (FR-01): stub client raising an error whose text contains the provider's key; AnthropicProvider.stream", expected: "ProviderError without the key; ProviderError naming kind anthropic" }
    - { scenario: "T3 (FR-02): the repository's planner-profile.yaml; copies with: no name; prompt and prompt_file both absent; prompt_file outside the model folder; sampling key 'nope'; sampling value 'x'", expected: "loads with read_only true; ProfileError naming file and field for each invalid case" }
    - { scenario: "T4 (FR-03): webui.planner with providers:; legacy omlx: block only; neither; an unknown provider name; models() with a stub client listing two models and a failing remote provider", expected: "bindings as specified; 'No planner model configured' message; error naming the provider; the failing provider listed with a redacted error" }
    - { scenario: "T5 (FR-04): write_atomic to a new file, over an existing file with mode 0640, and with a write that raises", expected: "content written; mode kept; no temporary file left" }
    - { scenario: "T6 (FR-05): append events, read back; a truncated last line; a missing and a corrupt index.json", expected: "events in order; the truncated line skipped with one warning; index rebuilt with counts and last_use" }
    - { scenario: "T7 (FR-06): context for an item session with ai/context.md; a history over 80 % of a 1000-token window", expected: "system prompt, context block with model, context.md and stage report; oldest messages replaced by one-line summaries; last user message kept; estimate and window returned" }
    - { scenario: "T8 (FR-07): tools with a stub MCP client offering read_file and write_file; a model call of write_file; read_guide with '../x', an absolute path and a listed name; a reply needing 9 tool rounds", expected: "only read-only and GUI tools offered; write_file refused at call time; read_guide refuses all but listed names; the 9th round ends without tools" }
    - { scenario: "T9 (FR-08, FR-09): POST a message with a stub provider (one tool round, then text) through TestServer with cookie, token header and Origin", expected: "202; chat.delta events then chat.message on the hub; session file holds user, assistant with tool call, tool and assistant messages with stats; a second POST during the reply gets 409; empty content 400; unknown model 400" }
    - { scenario: "T10 (FR-09, FR-03-04): POST sessions {kind:item, uuid} for a fixture item and an unknown uuid; GET the session", expected: "created once, then returned; 404; status line with current stage and next action" }
    - { scenario: "T11 (NFR-02): provider stub that echoes its key in an error; full reply through the route", expected: "the key appears in no session file, response body, event or log record" }
    - { scenario: "T12 (FR-10): static checks of static/chat.js and app.js: no external URL, no innerHTML, chat.delta and chat.message handled, Enter and Shift+Enter handling present; test_t13_static_checks extended with chat.js", expected: "all hold; test_t10_routes and server T14 pass unchanged" }
    - { scenario: "T13 (FR-11): config.template.yaml", expected: "the commented planner line is present under the webui block" }
  edge_cases:
    - "Use tmp_path; no network; stub the OpenAI client and the MCP client; never start a real MCP server in tests."
    - "Use the existing fixtures (fixture_project.py, webui_support.py)."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; all new tests pass; both checkers unchanged on dev/."
    - "Browser smoke (headless Chromium, not committed) against the server with a local stub OpenAI-compatible endpoint (an aiohttp app in the smoke script streaming a reply with reasoning and one tool call): open the project session, send a message, see the streamed text, the collapsed reasoning and tool call and the statistics; open an item session from the list; both layouts; dark appearance; no console message. Record in the report."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) tool-call arguments not assembled across chunks: T1 fails; (M2) redact() skipped in stream errors: T2 fails; (M3) sampling key validation removed: T3 fails; (M4) write_atomic without cleanup: T5 fails; (M5) truncated line not skipped: T6 fails; (M6) the last user message summarised: T7 fails; (M7) call-time tool check removed: T8 fails; (M8) round limit removed: T8 fails; (M9) concurrent replies allowed: T9 fails; (M10) session error text not redacted: T11 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-e534ddb0-webui-planner-chat.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; feat(core) for providers.stream and atomic.py, feat(webui) for the chat, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/atomic.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/chat/__init__.py, profiles.py, binding.py, sessions.py, context.py, tools.py, runner.py", content: "new (FR-02 to FR-08)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-09)" }
    - { path: "ai/webui/static/chat.js (new), app.js, app.css, index.html", content: "FR-10" }
    - { path: "ai/engine/config.template.yaml", content: "modified (FR-11)" }
    - { path: "tests/core/, tests/webui/ (new modules; existing modules only for added cases, such as adding chat.js to test_t13_static_checks)", content: "FR-12" }
    - path: "dev/reports/report-e534ddb0-webui-planner-chat.md"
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
        names, mutation results M1 to M10, browser smoke); 4.0 Governance
        checks; 5.0 Deviations from this prompt (or 'None'); 6.0
        Observations (pre-existing defects noticed in passing, one line
        each, not fixed) and open points for the planner, including what
        the operator should check live with oMLX; 7.0 Session branch,
        starting commit and all commit hashes.

success_criteria:
  - "FR-01 to FR-12 implemented as specified; all new tests present and passing"
  - "Mutations M1 to M10 fail their named tests"
  - "Full suite: no failures beyond the recorded baseline; the engine and existing webui tests pass unchanged"
  - "Both checkers on dev/ unchanged from the baseline"
  - "Browser smoke recorded"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all commit hashes"

notes: "The planner reviews the session branch; the operator checks the chat live in GTach with the oMLX planner model (webui.planner set, ai/chat/sessions/ in .gitignore) before merging fast-forward only. After review the planner records the planner profile in governance (12.17) and updates ai/core/README.md (atomic.py). A verification audit by an independent session follows (governance P02.10.1). Work item 2b2 (settings drawer, project profiles, model load and unload, message actions) follows."
```

Copyright (c) 2026 William Watson. MIT License.
