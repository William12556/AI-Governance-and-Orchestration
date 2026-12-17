Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-fede76db"
  task_type: "code_generation"
  source_ref: "change-fede76db"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-fede76db"
    change_iteration: 1

context:
  purpose: >
    Fix the deferred low and info items of the web GUI live checks and
    audits of 2026-12-16/17 in one change: the Model tab redraws on engine
    and reply events (LC4-01, O-LC5-1) and disables Load while the load
    state is unknown (O-LC4-2); the configuration writer refuses to append a
    parent the parsed file already holds (audit-b5ecda1f F-01) and checks
    the file again immediately before the rename (F-02); the DEBUG lines of
    the live context-window queries log no base_url credentials
    (audit-8e6618ed O-01); tests close the named gaps.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/webui/static/chat.js (the 'state' handler near the end,
    onMessage); ai/webui/static/chat-settings.js (details, drawLoad,
    configChanged); ai/webui/src/services/config_writer.py (apply,
    _top_level, PARENTS, CONCURRENT); ai/core/src/atomic.py (write_atomic);
    ai/core/src/providers.py (query_omlx_context_window,
    query_models_api_context_window); ai/webui/src/chat/runner.py (window,
    WINDOW_TTL, model_info, _refuse_running, set_role);
    ai/webui/src/chat/binding.py (endpoint, which already strips
    credentials for display); tests/webui/test_webui_model_tab_roles.py (G6,
    G9, G10, G11 styles); tests/webui/test_webui_chat_services.py
    (test_t7_context_for_item_session); tests/webui/test_webui_chat_alternation.py
    (mistral_alternation, R1 to R7); tests/core/test_stream_atomic.py;
    tests/engine/test_providers.py (H1 to H8);
    dev/audit/closed/audit-b5ecda1f-verification-2026-12-17.md §5.1 (W4, W6,
    W9), §5.2 (R2), §7.4, §7.5; dev/audit/closed/audit-0ba10345-verification-2026-12-16.md
    (C1 to C8); dev/audit/closed/audit-c618f79d-verification-2026-12-17.md
    §5.0 (B3, B10), O-02.
  knowledge_references:
    - "dev/change/change-fede76db-webui-model-tab-defect-bundle.md (rational.requirements FR-01 to FR-07 are normative)"
    - "dev/issue/issue-fede76db-webui-model-tab-defect-bundle.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation; HTTP tests use local servers or stubs only."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: no existing assertion changes, except test_t7_context_for_item_session (FR-06, O-02: the summary comparison becomes exact). Name it in report §2.0 with file, line, old and new form. Any other conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent; actions keep runBusy."
    - "Security: no key, header value, userinfo or query token in any log record at any level; test at DEBUG."
    - "Docstrings and comments of changed code name change-fede76db and the FR id; each changed file's module docstring or header comment gains a change-fede76db paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-07 as written in change-fede76db rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 chat.js: in the 'state' handler, call settings.configChanged() when areas includes 'config' or 'engine'. In onMessage, when data.session === state.current, also call settings.configChanged() (after the existing reload). configChanged keeps its guards (drawer open, Model tab, afterInteraction, no focused input, select or textarea in the drawer)."
      - "FR-02 chat-settings.js drawLoad: load.disabled is also true when state === 'unknown'; then load.title = 'oMLX is not reachable or does not list this model'. Unload unchanged."
      - "FR-03 config_writer.apply: after old = _parse(text) and the kind checks, for name = PARENTS[kind]: if name in old and _top_level(_split(text), name) is None, raise ConfigWriteError(f\"{name}: written in a form the GUI cannot edit (a quoted key or a byte order mark); edit ai/config.yaml by hand\", name) (status 409). This runs before _intended, so a quoted \"roles\": no longer reaches LEGACY_UNRESOLVED."
      - "FR-04 atomic.write_atomic(path, data, check=None): when check is not None, call check() after os.chmod and before os.replace, inside the existing try, so the temporary file is removed when it raises. config_writer.apply: keep the existing re-read before the write and pass check=lambda: <raise ConfigWriteError(CONCURRENT, _key_of(change)) when path.read_bytes() != raw>. No other caller of write_atomic changes."
      - "FR-05 providers.py: add _log_url(url) returning the URL with userinfo, query and fragment removed (urllib.parse.urlsplit; netloc rebuilt from hostname and port, IPv6 hosts in brackets); use it in both DEBUG lines. The request URL is unchanged."
      - "FR-06 Tests K6 to K12 below; test_t7_context_for_item_session compares the summary lines exactly (expected list equal, and summarised == 4)."
      - "FR-07 dev/design/design-7d400678-web-gui.md: append to the §8.1 'Model tab (v1.15)' item: ' An open Model tab is redrawn when ai/config.yaml or the engine state changes and when a reply of the open session ends; Load is disabled while the load state is unknown (change-fede76db).' Append to the §7.11 'Model settings (v1.15)' item: ' A parent key the GUI cannot find as written (a quoted key, a byte order mark) is refused, never added a second time. The file is checked again immediately before the new file replaces it; an editor save in the instant of that replacement can still be lost (change-fede76db).' Version History row '| 1.18 | 2026-12-17 | §7.11 writer refusals and the remaining race; §8.1 Model tab redraws and Load while unknown (change-fede76db) |'; amend the Status line as for v1.17. No other design text."
    technical:
      language: "Python; JavaScript (ES modules); Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/, ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "No new module. One optional keyword argument in write_atomic, one refusal and one check callback in config_writer.apply, one log helper in providers, three event hooks and one disabled condition in the front end."
  components:
    - name: "atomic.write_atomic"
      type: "Python function (ai/core/src/atomic.py)"
      purpose: "Atomic replacement with an optional check immediately before the rename (FR-04)"
      interface:
        inputs:
          - { name: "path", type: "str | Path", description: "target file" }
          - { name: "data", type: "str | bytes", description: "new content" }
          - { name: "check", type: "Callable[[], None] | None", description: "called before os.replace; may raise" }
        outputs: { type: "None", description: "target replaced, or unchanged when check raises" }
        raises: ["whatever check raises, after the temporary file is removed"]
      logic: ["mkstemp, write, fsync, chmod, check(), os.replace; on any exception remove the temporary file and re-raise"]
    - name: "providers._log_url"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "A URL for log lines without credentials (FR-05)"
      interface:
        inputs: [{ name: "url", type: "str", description: "request URL" }]
        outputs: { type: "str", description: "scheme://host[:port]/path, no userinfo, query or fragment" }
        raises: []
      logic: ["urlsplit; rebuild netloc from hostname and port; drop query and fragment; on any parsing error return '<url>'"]
  dependencies:
    internal: ["atomic", "providers", "services.config_writer", "chat.runner", "chat.context"]
    external: []

testing:
  unit_tests:
    - { scenario: "K1 (FR-01): static check of chat.js: the state handler calls settings.configChanged for 'engine' and 'config'; onMessage calls it for the open session", expected: "the three call sites are present (G11 style)" }
    - { scenario: "K2 (FR-02): static check of chat-settings.js drawLoad", expected: "Load disabled for state 'unknown', with the specified title" }
    - { scenario: "K3 (FR-03): ai/config.yaml with (a) a quoted \"webui\": holding only planner:, (b) a UTF-8 BOM before webui:, (c) a quoted \"roles\":, (d) a quoted \"context\": holding model_context_windows; apply the matching change", expected: "409 with the FR-03 message naming the key; the file's bytes unchanged; for (c) the message does not contain 'legacy'" }
    - { scenario: "K4 (FR-04): write_atomic with a check that raises", expected: "the exception propagates; the target's bytes unchanged; no '.<name>.*.tmp' file left in the directory; check is called after the temporary file holds the new data (assert inside check)" }
    - { scenario: "K5 (FR-04): config_writer.apply where the file is changed inside write_atomic's check window (monkeypatch atomic.write_atomic to write a hand edit to the target, then call the original with the same check)", expected: "409 CONCURRENT; the hand edit is kept" }
    - { scenario: "K6 (FR-05): caplog at DEBUG; query_models_api_context_window and query_omlx_context_window with base_url 'http://user:pw@127.0.0.1:<port>/v1?token=abc#f' against a local stub server", expected: "the DEBUG records hold the host, port and path, and none holds 'user', 'pw', 'token', 'abc' or '#f'" }
    - { scenario: "K7 (FR-06, audit-b5ecda1f A1): a hand edit made inside apply's check argument (after the first read, before the re-read)", expected: "409 CONCURRENT; the hand edit is kept (W6)" }
    - { scenario: "K8 (FR-06, audit-b5ecda1f A2, A11): POST /api/chat/roles with engine_state idle at the pre-check and running at the check under the lock", expected: "409 'Role change refused: an engine run is in progress'; engine_state called twice; the file unchanged (R2)" }
    - { scenario: "K9 (FR-06, audit-0ba10345 C1 to C3, C8): runner.window called twice for one provider and model within WINDOW_TTL, once for another provider with the same model, and again after WINDOW_TTL (monkeypatched time.monotonic)", expected: "the live query runs once for the first two calls, once for the other provider, and again after the TTL" }
    - { scenario: "K10 (FR-06, audit-0ba10345 C4, C5): runner.window and runner.model_info with a context function stub that records threading.get_ident()", expected: "the recorded thread differs from the event loop's thread" }
    - { scenario: "K11 (FR-06, audit-c618f79d B3, B10): events assistant (2,000 characters), user 'Q.', assistant 'Answer.', user 'Next.' at window 600", expected: "summarised == 1; the messages after the system messages are 'Q.', 'Answer.', 'Next.'" }
    - { scenario: "K12 (FR-06, O-02): test_t7_context_for_item_session with an exact comparison", expected: "passes at the change; fails with the change-16b7d8f8 cut loop (mutation N11)" }
  edge_cases:
    - "FR-03: a file that holds no parent key at all still gets the appended block (existing G tests)."
    - "FR-05: a base_url without credentials logs the same URL as before."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; K1 to K12 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (N1) 'engine' not handled in the state handler: K1 fails. (N2) onMessage without configChanged: K1 fails. (N3) Load not disabled for 'unknown': K2 fails. (N4) the FR-03 refusal removed: K3 fails. (N5) check ignored by write_atomic: K4, K5 fail. (N6) the raw URL logged: K6 fails. (N7) the re-read before the write removed (audit A1): K7 fails. (N8) the check under the lock not passed to apply (audit A2): K8 fails. (N9) window cache never read (C1): K9 fails. (N10) cache key without the provider (C2): K9 fails. (N11) the change-16b7d8f8 inner cut loop restored: K12 fails. (N12) the first cut step of 2 (audit B10): K11 fails. (N13) window() on the event loop thread (C4): K10 fails. Record results."
    - "Smoke (headless Chromium, as audit-b5ecda1f §5.3, stub providers, oMLX admin stubbed): (S1) with the Model tab open, a state event of area engine (engine state file changed) redraws the tab without reopening; (S2) a reply of the open session ends and the Planner section's context use changes without reopening; (S3) with the oMLX admin stub failing, the load state reads unknown and Load is disabled with the title. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-fede76db-webui-model-tab-defect-bundle.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core) for atomic.py and providers.py, fix(webui) for config_writer, chat.js and chat-settings.js, test(...) for tests, docs(dev) for the design text, docs(dev) for the report and prompt move. Keep each commit's suite green where practical"
  files:
    - { path: "ai/webui/static/chat.js", content: "modified (FR-01)" }
    - { path: "ai/webui/static/chat-settings.js", content: "modified (FR-02)" }
    - { path: "ai/webui/src/services/config_writer.py", content: "modified (FR-03, FR-04)" }
    - { path: "ai/core/src/atomic.py", content: "modified (FR-04)" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-05)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-07 only)" }
    - { path: "tests/webui/, tests/core/, tests/engine/", content: "added K1 to K12 (new files tests/webui/test_webui_defect_bundle.py and, if needed, additions to tests/core/test_stream_atomic.py and tests/engine/test_providers.py); test_t7_context_for_item_session as constraints permit" }
    - path: "dev/reports/report-fede76db-webui-model-tab-defect-bundle.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with the changed existing assertion);
        3.0 Test results (baseline and final counts, K1 to K12, N1 to N13,
        smoke S1 to S3); 4.0 Governance checks; 5.0 Deviations; 6.0
        Observations; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0. Complete in one commit: no
        placeholders.

success_criteria:
  - "FR-01 to FR-07 met; K1 to K12 pass; N1 to N13 each fail their tests; smoke S1 to S3 pass"
  - "No key, userinfo or query token in any log record at any level in K6"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Change 1 of 2 (operator decision 2026-12-17); R-07 session archive and delete follows. The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows (P02.10.1); then an operator live check in solax-modbus."
```

Copyright (c) 2026 William Watson. MIT License.
