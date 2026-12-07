Created: 2026 December 7

```yaml
prompt_info:
  id: "prompt-6f872f37"
  task_type: "debug"
  source_ref: "change-6f872f37"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-07"
  iteration: 1
  coupled_docs:
    change_ref: "change-6f872f37"
    change_iteration: 1

context:
  purpose: >
    Remediate audit-e534ddb0 F-01, O-02 and O-03: build chat providers off
    the event loop and remember a failed construction for a limited time;
    restore the work item title of an existing item session; pair every
    tool call with a result when a request is built.
  integration: >
    Line numbers at main 14d4fc4 (the same code is on
    claude/fervent-einstein-tcl3r3). ai/webui/src/chat/binding.py:
    MODELS_TTL (:33); Providers.__init__ with factory and clock (:118-127);
    Providers.provider (:140-152) caches instances by a configuration
    fingerprint and calls self.factory (make_provider) synchronously;
    Providers._list (:174-203) calls self.provider at :193 on the event
    loop. ai/webui/src/chat/runner.py: ChatService._run calls
    self.providers.provider at :257 on the event loop; the rest of the
    file already uses asyncio.to_thread for blocking work.
    ai/core/src/providers.py: make_provider and _resolve_api_key (Keychain
    lookup through subprocess.run, _KEYCHAIN_TIMEOUT 10 s); do not change
    this file. ai/webui/src/chat/sessions.py: SessionStore.create
    (:195-212) returns an existing entry unchanged;
    _entry_from_events (:161-174) titles an item session with its uuid;
    _put and _write_index (write_atomic) under self._lock.
    ChatService.open_item (runner.py:114-128) passes the title
    '<uuid> <work item title>'. ai/webui/src/chat/context.py: to_openai
    (:123-142) and build (:162-193), where history pairs each event with
    its message and the reduction loop skips role tool entries.
    Tests: tests/webui/test_webui_chat_services.py (T4 Providers with a
    factory and a clock at :116-121; test_t6_index_rebuilt :159;
    test_t6_ids_and_create :180, which asserts that create() without a
    title returns the existing entry unchanged; T7), and
    tests/webui/test_webui_chat_routes.py (svc.providers.factory =
    factory_for(provider) at :45). tests/webui/chat_support.py provides
    StubProvider and factory_for. Every existing assertion must keep
    passing unchanged.
  knowledge_references:
    - "dev/change/change-6f872f37-chat-provider-off-loop.md"
    - "dev/issue/issue-6f872f37-chat-provider-off-loop.md"
    - "dev/audit/audit-e534ddb0-verification-2026-12-06.md §6.4 F-01, §7.0 O-02, O-03, §2.0 probe P5"
    - "dev/change/change-e534ddb0-webui-planner-chat.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Base: create your session branch from origin/claude/fervent-einstein-tcl3r3 (main 14d4fc4 plus the audit and this triple), not from main."
    - "Files: change only ai/webui/src/chat/binding.py, runner.py, sessions.py, context.py, tests/webui/test_webui_chat_services.py and tests/webui/test_webui_chat_routes.py (added cases only; tests/webui/chat_support.py may gain helpers). Do not change ai/core/, the front end, server.py or the engine."
    - "Session files stay append-only: nothing may rewrite, truncate or rename a .jsonl file; index.json is written only through write_atomic."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Do not fix anything outside FR-01 to FR-04. Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Four requirements with the tests under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (off the loop) No call of Providers.provider, and so no call of the factory, runs on the event loop thread: Providers._list and ChatService._run call it through asyncio.to_thread. Search ai/webui/src for every other call of .provider( on the loop and move it too, naming each in the report. Construction is serialised by a threading.Lock in Providers, so one provider is not built twice at once. Comment: change-6f872f37 (audit-e534ddb0 F-01)."
      - "FR-02 (failed construction remembered) When the factory raises ConfigError, Providers records (fingerprint, error, time from self.clock) for that name and, for FAILURE_TTL seconds (a module constant, 60), raises the same error text again without calling the factory, while the provider's configuration fingerprint is unchanged. A changed fingerprint, the expiry of FAILURE_TTL or Providers.invalidate() clears the entry. A successful construction is cached as today. Other exceptions are not cached."
      - "FR-03 (item title) SessionStore.create(session_id, title=t) for an existing entry whose title differs from a non-empty t stores the entry with title t (via _put, under the lock) and returns (updated entry, False). Without a title, or with the same title, the existing entry is returned unchanged and index.json is not written. Comment: change-6f872f37 (audit-e534ddb0 O-02)."
      - "FR-04 (paired tool calls) context.build adds, for each tool call id of an assistant message that has no role tool message with that tool_call_id among the messages that directly follow it, a role tool message {tool_call_id: id, content: 'Error: no result was recorded for this tool call (the reply was interrupted).'} after that assistant message's existing tool results. The placeholder is part of the request only; nothing is written to the session file. The reduction loop treats a placeholder like a stored tool result, so a summary never keeps a tool message whose call was cut. Comment: change-6f872f37 (audit-e534ddb0 O-03)."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat/"]

design:
  architecture: "Changes inside the existing chat services; no new module, no interface change."
  components:
    - name: "Providers"
      type: "class"
      purpose: "Provider instances built in a thread, with a time-limited failure cache"
      interface:
        inputs: [{ name: "name, config", type: "str, dict", description: "as today" }]
        outputs: { type: "provider", description: "as today" }
        raises: ["ConfigError"]
      logic: ["lock; check success cache; check failure cache; build; record success or ConfigError"]
  dependencies:
    internal: ["providers.make_provider", "atomic.write_atomic"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): GET /api/chat/models with a factory that sleeps 0.5 s synchronously", expected: "the largest gap between ticks of a 10 ms loop task during the request is below 0.2 s; the response lists the provider" }
    - { scenario: "T2 (FR-01): a reply (POST message) with the same slow factory and an empty provider cache", expected: "loop lag below 0.2 s while the provider is built; the reply completes" }
    - { scenario: "T3 (FR-02): a factory raising ConfigError, clock controlled", expected: "two provider() calls within FAILURE_TTL call the factory once and both raise the same text; after FAILURE_TTL, after a configuration change or after invalidate() the factory is called again; a successful factory is still called once" }
    - { scenario: "T4 (FR-03): item session created with title A, index.json deleted, list rebuilt (title is the uuid), ChatService.open_item for the work item", expected: "entry title '<uuid> <work item title>'; create() without a title or with the same title leaves index.json unwritten (mtime or a write_atomic spy)" }
    - { scenario: "T5 (FR-04): session events user, assistant with tool calls c1 and c2, tool result for c1 only, user", expected: "build() messages contain a tool message for c2 with the placeholder text directly after the c1 result; a fully paired history is unchanged; the session file is byte-identical before and after" }
    - { scenario: "T6 (FR-04): the same unpaired history under a small window that forces a summary cut", expected: "no tool message in the request lacks its assistant tool call" }
  edge_cases:
    - "Loop lag tests must be robust on a loaded runner: measure the largest tick gap, not the total time; 0.2 s against a 0.5 s block."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/governance/software-engineering/linter.py dev and protocol_checker.py dev (use the paths CLAUDE.md names); record counts."
    - "After the change: the same commands; no new failures; T1 to T6 pass; both checkers 0 errors."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) Providers._list calls self.provider directly: T1 fails. (M2) ChatService._run calls self.providers.provider directly: T2 fails. (M3) no failure cache: T3 fails. (M4) create() returns the existing entry unchanged: T4 fails. (M5) no placeholder in build(): T5 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-6f872f37-chat-provider-off-loop.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for the code, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/binding.py", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-04)" }
    - { path: "tests/webui/test_webui_chat_services.py", content: "added cases" }
    - { path: "tests/webui/test_webui_chat_routes.py", content: "added cases" }
    - { path: "tests/webui/chat_support.py", content: "helpers only if needed" }
    - path: "dev/reports/report-6f872f37-chat-provider-off-loop.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final counts, T1 to T6,
        loop lag measured, M1 to M5); 4.0 Governance checks; 5.0 Deviations
        (or 'None'); 6.0 Observations, including what the operator should
        check; 7.0 Session branch, base commit and all commit hashes.

success_criteria:
  - "FR-01 to FR-04 met; T1 to T6 pass; M1 to M5 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged; both checkers 0 errors on dev/"
  - "git diff against the base touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch, base and all hashes"

notes: "Remediation round of change-e534ddb0 (governance P02.11). The operator merges fast-forward only; one verification audit then covers change-6f872f37, and change-e534ddb0 closes with it."
```

Copyright (c) 2026 William Watson. MIT License.
