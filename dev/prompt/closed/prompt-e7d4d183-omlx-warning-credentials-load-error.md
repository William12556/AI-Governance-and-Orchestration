Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-e7d4d183"
  task_type: "code_generation"
  source_ref: "change-e7d4d183"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-e7d4d183"
    change_iteration: 1

context:
  purpose: >
    Remove base_url credentials from the oMLX WARNING line (audit-fede76db
    O-02) and keep a failed Load or Unload's error visible across Model tab
    redraws (audit-fede76db F-01, O-01).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/core/src/providers.py (query_omlx_context_window,
    query_models_api_context_window); ai/webui/static/chat-settings.js
    (details, show, drawLoad, run, render, view, configChanged);
    ai/webui/static/busy.js (runBusy, interacting, afterInteraction);
    dev/audit/audit-fede76db-verification-2026-12-17.md §6.1, §6.2;
    tests/webui/test_webui_defect_bundle.py (K2, K6 styles).
  knowledge_references:
    - "dev/change/change-e7d4d183-omlx-warning-credentials-load-error.md (rational.requirements FR-01 to FR-03 are normative)"
    - "dev/issue/issue-e7d4d183-omlx-warning-credentials-load-error.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No design, governance, template, checker or README change. Another session may change chat.js, app.css, sessions.py, runner.py, server.py and design-7d400678 in parallel: do not touch them."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent."
    - "Docstrings and comments of changed code name change-e7d4d183 and the FR id; each changed file's module docstring or header comment gains a change-e7d4d183 paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-03 as written in change-e7d4d183, with the precisions below."
  requirements:
    functional:
      - "FR-01 providers.py query_omlx_context_window: the except branch becomes: status = f\" (HTTP {exc.code})\" if isinstance(exc, urllib.error.HTTPError) else \"\"; log.warning(\"oMLX admin query failed for '%s': %s%s\", model_name, type(exc).__name__, status). Nothing else in the function changes."
      - "FR-02 chat-settings.js drawLoad: const load = button('Load', 'b sm', () => runBusy(load, () => run('load'))); the same for Unload. run(action): delete view.loadErrors[key]; err.textContent = ''; disable the buttons and append the progress text as now; on success as now (render when the tab is open; ctx.changed('model')); on failure: view.loadErrors[key] = e.message; if the Model tab is open and the drawer visible, render(); otherwise write e.message into err as now. The captured buttons are not re-enabled. view gains loadErrors: {} at creation. show(m): after the load state row, err.textContent = view.loadErrors[key] || m.load.error || '' (an existing error text from other sources is not cleared when neither is set: write only when one of them is set)."
    technical:
      language: "Python; JavaScript (ES modules)"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src and ai/webui/static"]

design:
  architecture: "No new module; one log line and three functions of the Model tab."
  components:
    - name: "query_omlx_context_window failure log"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "Log failures without exception text (FR-01)"
      interface:
        inputs: [{ name: "model_name, base_url", type: "str", description: "unchanged" }]
        outputs: { type: "int | None", description: "unchanged" }
      logic: ["except: exception type name and HTTP status only"]
    - name: "Model tab Load and Unload"
      type: "JavaScript functions (ai/webui/static/chat-settings.js)"
      purpose: "Actions under runBusy; failure message kept per model key and shown after redraws (FR-02)"
      interface:
        inputs: [{ name: "action", type: "'load' | 'unload'", description: "the requested action" }]
        outputs: { type: "Promise<void>", description: "the section redrawn" }
      logic: ["runBusy wraps run", "view.loadErrors[key] set on failure, deleted at the start of an action", "show() writes the kept error"]
  dependencies:
    internal: ["providers", "chat-settings.js", "busy.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "P1 (FR-01): query_omlx_context_window with base_url http://user:s3cret@omlx.local/v1, omlx.local/v1?token=s3cret, user:s3cret@127.0.0.1/v1 and http://user:s3cret@127.0.0.1:9/v1; WARNING capture", expected: "None returned; one WARNING per call starting \"oMLX admin query failed for 'm1': \" followed by an exception type name; no record at any level holds 's3cret', 'token' or 'user:'" }
    - { scenario: "P2 (FR-01): a local stub server answering 500", expected: "WARNING ends with 'HTTPError (HTTP 500)'" }
    - { scenario: "P3 (FR-02): static check of chat-settings.js", expected: "Load and Unload call runBusy around run; run sets and deletes view.loadErrors[key]; the failure path calls render() and has no b.disabled = false for the captured buttons; show writes view.loadErrors[key] before m.load.error; view is created with loadErrors" }
  edge_cases:
    - "A failed Load while the drawer is closed: the error is kept and shown on the next open."
    - "The planner and a role section on the same model key: both show the kept error (accepted)."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; P1 to P3 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) the WARNING logs exc again: P1 fails. (M2) the HTTP status dropped: P2 fails. (M3) runBusy removed around run for Load: P3 fails. (M4) the failure path re-enables the captured buttons instead of render(): P3 fails. (M5) show ignores view.loadErrors: P3 fails. Record results."
    - "Smoke (headless Chromium, as report-fede76db §3.0, stub providers and a stubbed omlx_admin load that fails after 2 s): (S1) Load clicked; during the delay write ai/state/run.json (engine state event); after the failure the section shows the error text and the load state of a fresh draw. (S2) Close and reopen the drawer: the error is still shown. (S3) Load again with the stub succeeding: no error text. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-e7d4d183-omlx-warning-credentials-load-error.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core) for FR-01, fix(webui) for FR-02, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01)" }
    - { path: "ai/webui/static/chat-settings.js", content: "modified (FR-02)" }
    - { path: "tests/webui/test_webui_load_error_log.py", content: "new (P1 to P3)" }
    - path: "dev/reports/report-e7d4d183-omlx-warning-credentials-load-error.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, P1 to P3, M1 to M5, smoke S1 to S3); 4.0 Governance checks;
        5.0 Deviations; 6.0 Observations; 7.0 Session branch, starting commit
        and all commit hashes. Version History row 1.0. Complete in one
        commit: no placeholders.

success_criteria:
  - "FR-01 to FR-03 met; P1 to P3 pass; M1 to M5 each fail their tests; smoke S1 to S3 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Runs in parallel with change-d94195f2 (no shared file). The planner reviews the branch; the operator merges per CLAUDE.md §4.0 (a merge commit if main has moved); a verification audit follows; the operator live check covers change-fede76db and this change together."
```

Copyright (c) 2026 William Watson. MIT License.
