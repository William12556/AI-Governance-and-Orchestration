Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-c618f79d"
  task_type: "code_generation"
  source_ref: "change-c618f79d"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-c618f79d"
    change_iteration: 1

context:
  purpose: >
    Remediate the verification audit of change-16b7d8f8 (the one
    remediation round, P02.11): the summarisation cut in context.build
    stops only on an operator message, so no summarised request starts
    the messages the Mistral alternation rule counts with an assistant
    message (F-01, and the pre-existing case O-07 by operator decision);
    close the test gaps of F-02.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/audit/audit-16b7d8f8-verification-2026-12-17.md §4.2, §5.0
    (A7, A9), §6.0, §8.0, §9.0 O-07; ai/webui/src/chat/context.py (build,
    _answered, _merged); tests/webui/test_webui_chat_alternation.py
    (mistral_alternation, T7, T8); tests/webui/test_webui_chat_services.py
    (test_e7_tool_message_prevents_merge and every test that asserts the
    summarised count or the messages kept after a cut);
    dev/design/design-7d400678-web-gui.md §8.2.
  knowledge_references:
    - "dev/change/change-c618f79d-chat-tool-round-alternation-remediation.md (rational.requirements FR-01 to FR-03 are normative)"
    - "dev/issue/issue-c618f79d-chat-tool-round-alternation-remediation.md"
    - "dev/change/change-16b7d8f8-chat-tool-round-alternation.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: assertions on the summarised count, or on which messages a summarised request keeps, may change where FR-01 moves the cut; the comment of test_e7_tool_message_prevents_merge changes (FR-02). Name each changed assertion in report §2.0 with file, line, old and new value and the reason. Any other existing assertion that conflicts: stop."
    - "Docstrings and comments of changed code name change-c618f79d and the FR id; the module docstring of context.py gains a change-c618f79d paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-03 as written in change-c618f79d rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 In build, replace the inner loop condition of the cut ('role tool or NO_REPLY_MARK') with: while cut < last_user and history[cut][1].get('role') != 'user': cut += 1. The check uses the message role, so a merged operator entry counts as an operator entry. Keep the outer loop, last_user, assemble and the summary-line rules unchanged; NO_REPLY_MARK stays for the summary-line filter."
      - "FR-02 Tests R5 to R7 below; the E7 comment."
      - "FR-03 dev/design/design-7d400678-web-gui.md: in §8.2, after the change-16b7d8f8 sentence in the paragraph 'Context window and request', add: 'When messages are summarised, the summary ends before an operator message, so the request continues with an operator message (change-c618f79d).' Add Version History row '| 1.17 | 2026-12-17 | §8.2 the summary ends before an operator message (change-c618f79d; audit-16b7d8f8 F-01) |' and amend the Status line as for v1.16. No other design text."
    technical:
      language: "Python; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat/ and tests/webui/"]

design:
  architecture: "No new function. One loop condition in build."
  components: []
  dependencies:
    internal: ["chat.context"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-01, F-01): audit P1 (user of 2,000 characters, assistant tool call, result, error, user) at windows 600 and 700", expected: "summarised > 0; the first non-system message is the operator message; mistral_alternation passes" }
    - { scenario: "R2 (FR-01, F-01): P1 plus error and a retry operator message, window 600", expected: "as R1; the retry is merged into the last operator message" }
    - { scenario: "R3 (FR-01, O-07): audit P2 (user of 2,000 characters, assistant, user), window 600", expected: "first non-system message user; rule passes" }
    - { scenario: "R4 (FR-01, O-07): audit P3 (user of 2,000 characters, assistant tool call, tool, assistant, user), window 600", expected: "first non-system message user; rule passes; no tool message without its call" }
    - { scenario: "R5 (FR-02, A9): user, assistant tool call, tool, error, user, assistant tool call, tool, error, user; no cut", expected: "two NO_REPLY messages, each directly before an operator message; rule passes" }
    - { scenario: "R6 (FR-02, A7): context._merged called directly on the pairs of user, assistant (tool call), tool, user", expected: "four entries; the two operator messages stay separate" }
    - { scenario: "R7 (FR-01): seeded property test (random.Random(16)), at least 500 sessions built from operator messages, assistant messages, answered and unanswered tool rounds and error events, each at windows 400, 800, 1,600 and 100,000", expected: "every request: the first non-system message is an operator message, rule passes, every tool message follows its call, the last operator message is a message, the events are unchanged" }
  edge_cases:
    - "A cut that reaches last_user: the request after the summary is the last operator message and what follows it."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; R1 to R7 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) the change-16b7d8f8 inner loop restored (tool or NO_REPLY_MARK): R1, R2 and R7 fail. (M2) the inner loop also stops on an assistant message without tool calls: R3 fails. (M3) audit A9, a placeholder after the first unanswered round only: R5 fails. (M4) audit A7, _merged merges across tool messages and assistant tool-call messages: R6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-c618f79d-chat-tool-round-alternation-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, test(webui) for tests, docs(dev) for the design text, docs(dev) for the report and prompt move. Keep each commit's suite green where practical (code and its adjusted assertions in one commit)"
  files:
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-01)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-03 only)" }
    - { path: "tests/webui/", content: "added R1 to R7 (tests/webui/test_webui_chat_alternation.py); existing assertions only as constraints permit" }
    - path: "dev/reports/report-c618f79d-chat-tool-round-alternation-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion);
        3.0 Test results (baseline and final counts, R1 to R7, M1 to M4);
        4.0 Governance checks; 5.0 Deviations; 6.0 Observations; 7.0
        Session branch, starting commit and all commit hashes. Version
        History row 1.0. Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-03 met; R1 to R7 pass; M1 to M4 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-16b7d8f8 (P02.11; operator decision 2026-12-17 to include audit O-07). The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit of the round follows (P02.10.1); then the operator live check in solax-modbus covers change-16b7d8f8 and this round."
```

Copyright (c) 2026 William Watson. MIT License.
