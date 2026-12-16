Created: 2026 December 16

```yaml
prompt_info:
  id: "prompt-8e6618ed"
  task_type: "code_generation"
  source_ref: "change-8e6618ed"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-16"
  iteration: 1
  coupled_docs:
    change_ref: "change-8e6618ed"
    change_iteration: 1

context:
  purpose: >
    Remediate the verification audit of change-0ba10345 (the one
    remediation round, P02.11): no key in any log line for any key value
    (F-01), no key sent to a redirect target (F-02), one summary line per
    merged operator message (F-03), the configuration template's
    per-model comments and Magistral values (F-04), and tests for the
    surviving mutations of the touched code (F-05).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/audit/audit-0ba10345-verification-2026-12-16.md §3.3, §4.0
    (M1, M3, R4, R6, E2), §6.3 to §6.5; ai/core/src/providers.py
    (query_models_api_context_window, OpenAICompatProvider.live_context_window,
    redact, make_provider); ai/webui/src/chat/context.py (_merged,
    summary_line, decision_prefixes, build); ai/engine/src/orchestrator.py
    (resolve_context_window, the legacy path's kind); ai/engine/config.template.yaml
    lines 115 to 135; tests/engine/test_providers.py (E2, E3);
    tests/webui/test_webui_chat_services.py (E7).
  knowledge_references:
    - "dev/change/change-8e6618ed-provider-context-window-remediation.md (rational.requirements FR-01 to FR-05 are normative)"
    - "dev/issue/issue-8e6618ed-provider-context-window-remediation.md"
    - "dev/audit/audit-0ba10345-verification-2026-12-16.md"
    - "dev/prompt/closed/prompt-0ba10345-provider-context-window.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation; HTTP tests use local servers or stubs only."
    - "Files: only those in deliverable.files. No design, governance, template (other than ai/engine/config.template.yaml lines named in FR-04), checker or README change."
    - "Existing tests: no existing assertion changes, except E3 assertions on the failure log text (FR-01 changes the text) and E7 assertions on summary lines of a merged entry (FR-03). Name each in report §2.0 with file, line and reason."
    - "Security: no key, header value or exception text in any log record at any level; test at DEBUG."
    - "Docstrings and comments of changed code name change-8e6618ed and the FR id; each changed code file's module docstring names change-8e6618ed."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-05 as written in change-8e6618ed rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 query_models_api_context_window: before building headers, if key is a non-empty str and any(ord(c) < 0x20 or ord(c) == 0x7f for c in key): log WARNING 'live context window query skipped for %s: the key contains a control character' (model only) and return None. In the except block log WARNING 'live context window query failed for %s: %s%s' with the model, type(exc).__name__ and, for urllib.error.HTTPError, ' (HTTP <code>)'; never str(exc), repr(exc) or any header. Keep the key replacement and redact() helpers out of the log path (they may remain for other uses). The DEBUG URL line stays (URL only)."
      - "FR-02 Build the request with an opener from urllib.request.build_opener(_NoRedirect) where _NoRedirect subclasses HTTPRedirectHandler and its redirect_request returns None (so a 3xx raises HTTPError); the failure is logged per FR-01 with its status. No other handler changes (proxies as the default opener)."
      - "FR-03 context._merged: a merged entry carries the list of its events (first event first). In build, where history entries before cut become summary lines, a merged entry gives one summary_line per event, in order. The request message of a merged entry, last_user and the merge rules are unchanged. Use a field on the merged entry or a parallel structure; keep _paired and summary_line unchanged."
      - "FR-04 ai/engine/config.template.yaml: line 129 comment 'vendor-validated fallback; oMLX max_context_window applies first (model_context_length 393216 is unvalidated and not used)'; lines 130 and 131 value 131072 with comments 'fallback; set max_context_window in oMLX (native maximum 131072)' and, for 6bit, the same plus 'retained: 6-bit remains a valid reviewer selection'. Keep alignment as far as practical; no other line."
      - "FR-05 Tests (see H5 to H8)."
    technical:
      language: "Python; YAML comments"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/ and ai/webui/src/"]

design:
  architecture: "No new module. A key check and a type-only failure log in the Models API query; a no-redirect opener; event lists on merged history entries."
  components:
    - name: "_NoRedirect"
      type: "Python class (ai/core/src/providers.py)"
      purpose: "Refuse redirects in the Models API query"
      interface:
        inputs: [{ name: "redirect", type: "urllib redirect", description: "any 3xx" }]
        outputs: { type: "None", description: "no redirected request; HTTPError raised" }
        raises: []
      logic: ["redirect_request returns None"]
  dependencies:
    internal: ["providers", "chat.context"]
    external: []

testing:
  unit_tests:
    - { scenario: "H1 (FR-01): keys ending in '\\r', '\\n', containing '\\x00' and '\\x7f'; caplog at DEBUG", expected: "None; no request made (stubbed urlopen not called); one WARNING 'skipped ... control character'; the key string, its repr and 'Bearer' appear in no record" }
    - { scenario: "H2 (FR-01): failures 401 (reason echoing the header), timeout, URLError, non-JSON, ValueError raised by urlopen; caplog at DEBUG", expected: "None; WARNING holds the type name and, for 401, '(HTTP 401)'; no record holds the key, 'Bearer' or the exception message" }
    - { scenario: "H3 (FR-02): two local HTTP servers; the first answers 302 (and 307) to the second", expected: "None; the second server receives no request; WARNING '(HTTP 302)' / '(HTTP 307)'" }
    - { scenario: "H4 (FR-03): events A, B (adjacent operator messages, an accepted decision before B), long answer, long last message, small window", expected: "the summary holds A's and B's lines in order, then the answer's; the last operator message stays a message" }
    - { scenario: "H5 (FR-05, M1): user, assistant, user (4,000 characters), user, window 1,000", expected: "the request ends with the merged operator message as a message (not summarised)" }
    - { scenario: "H6 (FR-05, M3): user A, a decision, user B adjacent to A", expected: "the merged content is 'A', blank line, the decision line, blank line, 'B'" }
    - { scenario: "H7 (FR-05, R4, R6): Models API query with a literal key and no secret (kind openai_compatible, local base_url) and with caplog at DEBUG", expected: "the bearer is the client key; no record at any level holds the key" }
    - { scenario: "H8 (FR-05, E2): resolve_context_window legacy path (no live_query argument) with a stubbed query", expected: "INFO 'tier 1: live oMLX admin query'" }
  edge_cases:
    - "A merged entry of three operator messages: three summary lines."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; H1 to H8 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (N1) the key check removed: H1 fails. (N2) str(exc) appended to the failure log: H2 fails. (N3) the default opener restored: H3 fails. (N4) one summary line per merged entry (first event only): H4 fails. (N5) audit M1: H5 fails. (N6) audit M3: H6 fails. (N7) audit R4 (headers logged at DEBUG): H7 fails. (N8) audit R6 (bearer from the secret): H7 fails. (N9) audit E2: H8 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-8e6618ed-provider-context-window-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core), fix(webui) for code, docs(engine) for the template, test(...) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-03)" }
    - { path: "ai/engine/config.template.yaml", content: "modified (FR-04, lines 129 to 131 only)" }
    - { path: "tests/engine/test_providers.py, tests/webui/", content: "added H1 to H8; existing assertions only as constraints permit" }
    - path: "dev/reports/report-8e6618ed-provider-context-window-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion);
        3.0 Test results (baseline and final counts, H1 to H8, N1 to N9);
        4.0 Governance checks; 5.0 Deviations; 6.0 Observations; 7.0
        Session branch, starting commit and all commit hashes. Version
        History row 1.0. Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-05 met; H1 to H8 pass; N1 to N9 each fail their test"
  - "No key, 'Bearer' header value or exception message in any log record at any level in H1 to H3 and H7"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-0ba10345 (operator decisions 2026-12-16; P02.11). The planner reviews the branch; the operator merges fast-forward only; a verification audit of the round follows (P02.10.1); the operator live check in solax-modbus covers change-0ba10345 and this round. Change D (change-b5ecda1f) starts after this round is merged."
```

Copyright (c) 2026 William Watson. MIT License.
