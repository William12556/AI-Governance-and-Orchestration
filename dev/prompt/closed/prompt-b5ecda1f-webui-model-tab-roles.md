Created: 2026 December 16

```yaml
prompt_info:
  id: "prompt-b5ecda1f"
  task_type: "code_generation"
  source_ref: "change-b5ecda1f"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-16"
  iteration: 1
  coupled_docs:
    change_ref: "change-b5ecda1f"
    change_iteration: 1

context:
  purpose: >
    Web GUI change D (M6): the chat drawer's Model tab manages the planner
    (this session), the worker and the reviewer separately; the GUI writes
    the engine roles, the default planner and per-model context windows to
    ai/config.yaml without losing its comments; each section shows its
    provider's state; the chat picker shows full model names. Record design
    v1.15 first.
  integration: >
    Base: origin/main at or after the merge of change-0ba10345 and the
    commit that adds this prompt. Read first:
    dev/reports/report-7d400678-model-connections-review.md; dev/design/
    design-7d400678-web-gui.md §7.11, §8.1, §8.2, §16.0;
    ai/webui/src/chat/binding.py (read_config, providers_config,
    engine_roles, planner_binding, Providers.models, _list, find_model);
    ai/webui/src/chat/runner.py (model_info, load_model, settings, the
    unload refusal during a run); ai/webui/src/server.py
    (_add_chat_routes); ai/webui/src/services/writer.py (LOCK);
    ai/core/src/atomic.py (write_atomic); ai/core/src/engine_control.py
    (engine_state); ai/core/src/paths.py (state_dir); ai/core/src/providers.py
    (ROLES, build_role_bindings: the rules a configuration must satisfy);
    ai/webui/static/chat-settings.js (modelTab, act, render, refresh);
    ai/webui/static/chat.js (modelSel and the composer row); ai/webui/static/
    app.css; tests/webui/chat_support.py and the configuration fixtures of
    tests/webui/. Facts checked by the planner: roles entries in the
    downstream projects use the one-line flow form 'worker: { provider:
    omlx, model: "..." }' with aligned spacing; webui.planner may be absent;
    ai/config.yaml holds many comment lines; the 'config' area of the event
    hub watches ai/config.yaml, so a write publishes a state event.
  knowledge_references:
    - "dev/change/change-b5ecda1f-webui-model-tab-roles.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-b5ecda1f-webui-model-tab-roles.md"
    - "dev/reports/report-7d400678-model-connections-review.md"
    - "dev/design/design-7d400678-web-gui.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation; no test reaches a real endpoint."
    - "Files: only those in deliverable.files. In dev/design/ change only design-7d400678, and only with deliverable.design_text. No governance, template, checker or README change. No new dependency (no ruamel.yaml)."
    - "Existing tests: no existing assertion changes, except where the Model tab's structure is checked statically (name each in report §2.0 with its file, line and reason)."
    - "Security (design §6.0): every new POST under the security middleware (token, Origin); values come only from the request body and are validated; no key in any response; the writer writes only ai/config.yaml of the project root."
    - "Front end: no inline style attribute, no inline script, no external library, no innerHTML; text through textContent; busy state through busy.js runBusy as the other drawer actions."
    - "Docstrings and comments of new or changed code name change-b5ecda1f and the FR id; each changed file's header comment or module docstring names change-b5ecda1f."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-09 as written in change-b5ecda1f rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 services/config_writer.py, pure text functions plus one apply function. ConfigWriteError(message, key). Line model: a top-level key is a line matching '^<key>:' with nothing but optional spaces and an optional '# comment' after the colon; its block is the following lines that are blank, comment-only or indented more than zero, up to the next top-level line. Children are found by their indentation (the indentation of the block's first non-blank, non-comment line). Supported value forms: (a) one-line flow mapping 'worker: { provider: omlx, model: \"x\" }' with optional trailing comment: the text between the braces is replaced by 'provider: <p>, model: <m>' keeping the key's spacing before '{' and the trailing comment; (b) block mapping with exactly the child lines 'provider: ...' and 'model: ...' (any order, other children or comments between allowed): only those two values are replaced, keeping their trailing comments; (c) for model_context_windows a child line '<key>: <int>' where key is the model id quoted or unquoted: the value is replaced, or the line removed (window None), or a new line '<indent>\"<model>\": <window>' inserted after the last entry line (or after 'model_context_windows:' when it has none). Missing parents: an absent roles:, webui: or context: top-level key is appended at the end of the file, preceded by one blank line when the file does not end with one, as a block with two-space indentation and flow-form roles entries ('  worker:   { provider: <p>, model: \"<m>\" }', '  reviewer: { ... }'); an absent planner: under an existing webui: and an absent model_context_windows: under an existing context: are inserted as the block's first child line with the block's child indentation. Everything else is refused with a message naming the key: flow mappings over several lines, anchors or aliases, a value 'null' or '{}' for the parent, tabs in indentation, a duplicate key. Model ids and provider names are written as JSON strings (json.dumps), which YAML reads as double-quoted strings. Line endings of the file are kept; the file's final newline state is kept."
      - "FR-02 apply(project_root, change): under writer.LOCK read ai/config.yaml (missing file: refused, 'ai/config.yaml not found'), parse it with binding.read_config's rules, compute the new text (FR-01), parse the new text, and compare: the new mapping must equal the old mapping with exactly the intended change applied in Python (deep copy, set or delete the key); otherwise ConfigWriteError('the edit would change other values; not written'). Role changes: the provider must be in binding.providers_config(new); when roles: is absent, the intended change is roles = {worker: resolved, reviewer: resolved} from binding.engine_roles(old) with the changed role replaced (both must resolve; else refused 'roles cannot be resolved from the legacy omlx: block'). Context windows: a positive int, bool excluded. Then atomic.write_atomic. Return the new parsed configuration. Errors map to 400 (bad value) or 409 (layout cannot be edited, concurrent change, engine running for roles) with {error, field}."
      - "FR-03 ChatService.roles() -> {roles: {worker: {provider, model} | null, reviewer: ...}, source: 'roles' | 'legacy' | 'none', planner_default: '<provider>/<model>' | null, engine_running: bool}. engine_running: engine_control.engine_state(paths.state_dir(root)).status == 'running'. set_role(role, key): role in providers.ROLES; key a usable listed model (binding.find_model on self.models()); refused 409 'Role change refused: an engine run is in progress' while running; then config_writer; then self.providers.invalidate() and the window cache cleared. Routes: GET /api/chat/roles, POST /api/chat/roles {role, model}."
      - "FR-04 set_planner_default(key): a usable listed model; writes webui.planner; invalidate; no session changed. Route POST /api/chat/planner-default {model}."
      - "FR-05 set_context_window(key, window): key '<provider>/<model>' with a defined provider (the model need not be listed, so a window can be set for an unloaded model); window a positive int or null; writes or removes context.model_context_windows[<model>]; the window cache cleared. Not refused during a run. Route POST /api/chat/context-window {model, window}."
      - "FR-06 chat-settings.js modelTab: three sections, headings 'Planner (this session)', 'Worker (engine)', 'Reviewer (engine)'. Planner: details from GET /api/chat/model?session=<id> as today, load controls as today, and a button 'Use as default for new sessions' (disabled when the session model already is the default). Worker and Reviewer: data from GET /api/chat/roles and GET /api/chat/model?model=<role key>; a select of the usable listed models (optgroups per provider, as the chat picker) preselected with the role's model, Save enabled only when the selection differs, disabled with the note 'An engine run is in progress; roles cannot be changed.' while engine_running; a legacy note 'Saving writes a roles: block to ai/config.yaml.' when source is legacy. Every section: a number input 'Context window (fallback)' showing the configured entry if any, Save and Clear (FR-05); the shown window and its source come from GET /api/chat/model. Errors of an action appear in that section. After a successful write the tab re-renders from the server; a state event of area config refreshes an open Model tab."
      - "FR-07 binding.Providers._list: each provider entry gains 'checked' (ISO 8601 local time of the list call that produced it). Each section shows one line for its provider: 'Provider <name>: reachable, checked <HH:MM:SS>' or 'Provider <name>: <error>, checked <HH:MM:SS>' (or the reason for an unusable provider), with a Refresh button that calls GET /api/chat/models?refresh=1 and re-renders."
      - "FR-08 chat picker: CSS lets the select take the width of its longest option up to the composer row's free width (no fixed narrow width; min-width 0 kept for wrapping), and each option's title is its full model id; the optgroup labels unchanged."
      - "FR-09 Apply deliverable.design_text exactly, in a separate first commit 'docs(dev): design-7d400678 v1.15 (Model tab, configuration writer)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/"]

design:
  architecture: "One new service module (config_writer) used by three ChatService methods and three routes; the drawer's Model tab rebuilt in three sections from existing and new GET routes; a checked time in the model list; a CSS rule for the picker."
  components:
    - name: "config_writer"
      type: "Python module (ai/webui/src/services/config_writer.py)"
      purpose: "Line-preserving edits of roles, webui.planner and context.model_context_windows"
      interface:
        inputs: [{ name: "project_root, change", type: "Path, dict", description: "kind role|planner|window with its values" }]
        outputs: { type: "dict", description: "the new parsed configuration" }
        raises: ["ConfigWriteError(message, key, status)"]
      logic: ["read under writer.LOCK", "edit lines (FR-01)", "parse and compare (FR-02)", "write_atomic"]
  dependencies:
    internal: ["chat.binding", "services.writer.LOCK", "atomic", "engine_control", "paths", "providers.ROLES"]
    external: []

testing:
  unit_tests:
    - { scenario: "G1 (FR-01): set worker on a fixture with flow-form roles, aligned spacing, trailing comments and 40 comment lines elsewhere", expected: "only the worker line differs (byte comparison of all other lines); its trailing comment kept" }
    - { scenario: "G2 (FR-01): block-form roles with a comment between provider and model", expected: "only the two value lines change" }
    - { scenario: "G3 (FR-01, FR-02): legacy file without roles:", expected: "a roles: block appended with both roles resolved from omlx:, the changed role applied; omlx: lines unchanged" }
    - { scenario: "G4 (FR-01): webui absent; webui present without planner; planner in flow and block form", expected: "appended block; inserted first child; replaced values; other lines unchanged" }
    - { scenario: "G5 (FR-01): model_context_windows: quoted and unquoted keys; set existing, add new, remove; parent absent; context absent; 'model_context_windows: null' and '{}'", expected: "minimal line changes; null and {} refused naming the key" }
    - { scenario: "G6 (FR-01): refused layouts: multi-line flow mapping, anchor, tab indentation, duplicate key", expected: "ConfigWriteError naming the key; file unchanged (mtime and bytes)" }
    - { scenario: "G7 (FR-02): a crafted edit that would change another value (stubbed line editor)", expected: "refused 'would change other values'; file unchanged" }
    - { scenario: "G8 (FR-01): CRLF file; file without final newline; model id with '/', quotes and unicode", expected: "line endings and final newline state kept; ids round-trip through YAML exactly" }
    - { scenario: "G9 (FR-03): GET /api/chat/roles for roles:, legacy and none; POST /api/chat/roles with a usable model, an unlisted model, an unknown role, during a running engine (engine_state stubbed)", expected: "200 with the new binding and ai/config.yaml changed; 400; 400; 409 and file unchanged" }
    - { scenario: "G10 (FR-04, FR-05): planner-default and context-window routes; window 0, -1, true, '8', null", expected: "webui.planner written; window written or removed; bad values 400; context-window allowed while running; existing sessions keep their model" }
    - { scenario: "G11 (FR-06 to FR-08): static checks of chat-settings.js, chat.js and app.css (function bodies)", expected: "three section headings; the role Save posts to /api/chat/roles; the window controls post to /api/chat/context-window; the running note; the provider line uses 'checked'; options carry title; no fixed narrow width on the picker" }
    - { scenario: "G12: full suite", expected: "no failure beyond the baseline" }
  edge_cases:
    - "Concurrent hand edit: the file read under the lock is the base; a write never reverts a line it did not change."
    - "ai/config.yaml as a symlink: write_atomic replaces the name (record the behaviour in report §6.0)."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; G1 to G12 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), git fixture with a solax-modbus-like ai/config.yaml (flow roles, comments), stub providers omlx and mistral, 1440x900: (1) Model tab shows three sections; Planner follows the session; Worker and Reviewer show their roles; (2) change the reviewer, Save: git diff of ai/config.yaml shows one changed line; the section shows the new model; (3) engine_state stubbed running: role Save disabled with the note; a forced POST returns 409; (4) set a context window, then Clear: the entry added then removed; window source shown; (5) 'Use as default for new sessions': webui.planner written; a new session starts with it; the open session keeps its model; (6) provider stub failing: the section shows the error and the checked time; Refresh re-renders; (7) the chat picker shows the full 6Bit and 8Bit ids. No console message other than specified 4xx responses. Record each step."
    - "Mutations (not committed), full offline suite, each in its own worktree: (M1) the semantic comparison of FR-02 removed: G7 fails. (M2) the trailing comment dropped in the flow form: G1 fails. (M3) the running check removed: G9 fails. (M4) the legacy roles block written without the unchanged role: G3 fails. (M5) the window positive-int check removed: G10 fails. (M6) the final-newline state not kept: G8 fails. (M7) the option title removed: G11 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-b5ecda1f-webui-model-tab-roles.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) for code, test(webui) for tests, docs(dev) for the design, report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md (at v1.14), applied exactly:
    (a) Status line: replace 'and 2026-12-16 (v1.14).' with
        'and 2026-12-16 (v1.14 and v1.15).'
    (b) §7.11: add after the bullet that ends '*(See §16.0, DP-02.)*' the
        bullet '- Model settings (v1.15): the GUI writes three kinds of
        value to `ai/config.yaml`: `roles.worker` and `roles.reviewer`,
        `webui.planner`, and `context.model_context_windows` entries. Only
        the lines of the changed value are edited or inserted; the new text
        must parse to the old configuration with exactly that change, or
        nothing is written; a layout that cannot be edited that way is
        reported. A project with only the legacy `omlx:` block gets a
        `roles:` block. Role changes are refused while an engine run is in
        progress (change-b5ecda1f; operator decisions 2026-12-16).'
    (c) §8.1: add at the end of the section the bullet '- Model tab (v1.15):
        three sections in the chat drawer: Planner (the session's model,
        with "Use as default for new sessions" writing `webui.planner`),
        Worker and Reviewer (the engine roles, each with a model picker and
        Save). Each section shows the model's details, load controls for
        oMLX, a context window field that writes the configuration fallback,
        and its provider's state (reachable or the last error, with the time
        of the last check). The chat picker shows full model names
        (change-b5ecda1f).'
    (d) §16.0: in the DP-02 row replace 'Line-based update of changed keys
        in increment 4; if insufficient, a round-trip YAML library is
        considered (a new dependency)' with 'Line-based update with a
        semantic check, built for roles, `webui.planner` and
        `context.model_context_windows` in v1.15 (change-b5ecda1f); other
        keys with the Settings screen in increment 4; if insufficient, a
        round-trip YAML library is considered (a new dependency)'.
    (e) Version History: add after the 1.14 row the row
        '| 1.15 | 2026-12-16 | §7.11 model settings written to `ai/config.yaml`; §8.1 Model tab with Planner, Worker and Reviewer; §16.0 DP-02 (change-b5ecda1f; operator decisions 2026-12-16) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-09)" }
    - { path: "ai/webui/src/services/config_writer.py", content: "new (FR-01, FR-02)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-03 to FR-05)" }
    - { path: "ai/webui/src/chat/binding.py", content: "modified (FR-07)" }
    - { path: "ai/webui/src/server.py", content: "modified (routes FR-03 to FR-05)" }
    - { path: "ai/webui/static/chat-settings.js", content: "modified (FR-06, FR-07)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-08)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-06, FR-08)" }
    - { path: "tests/webui/", content: "added G1 to G11; existing assertions only as constraints permit" }
    - path: "dev/reports/report-b5ecda1f-webui-model-tab-roles.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, G1 to G12, the seven smoke steps, M1 to M7); 4.0 Governance
        checks; 5.0 Deviations; 6.0 Observations, including what the
        operator should check live in solax-modbus; 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.
        Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-09 met; G1 to G12 pass; M1 to M7 each fail their test; the seven smoke steps pass"
  - "No write of ai/config.yaml changes a line outside the intended value"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Change D of the web GUI (operator decisions 2026-12-16). Start only after change-0ba10345 is merged into main. The planner reviews the branch; the operator merges fast-forward only; a verification audit follows (P02.10.1); the operator checks live in solax-modbus."
```

Copyright (c) 2026 William Watson. MIT License.
