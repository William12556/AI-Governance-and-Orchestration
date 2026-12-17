Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-16b7d8f8"
  task_type: "code_generation"
  source_ref: "change-16b7d8f8"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-16b7d8f8"
    change_iteration: 1

context:
  purpose: >
    A chat session whose reply failed after a tool round is refused by
    oMLX chat templates of the Mistral family ('roles must alternate'),
    because they leave out tool results and assistant tool-call messages
    when they check alternation and so see two operator messages in a row.
    Add one assistant placeholder message to the request between a tool
    result and a following operator message (live check finding LC4-02).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/webui/src/chat/context.py (module docstring, MISSING_RESULT,
    to_openai, summary_line, _paired, _merged, _entry_events, build);
    tests/webui/test_webui_chat_services.py (the build tests, E7);
    dev/design/design-7d400678-web-gui.md §8.2 (paragraph 'Context window
    and request') and its Version History; dev/reports/report-7d400678-live-check-changes-e-d.md
    §3.3, §4.0.
  knowledge_references:
    - "dev/change/change-16b7d8f8-chat-tool-round-alternation.md (rational.requirements FR-01 to FR-03 are normative)"
    - "dev/issue/issue-16b7d8f8-chat-tool-round-alternation.md"
    - "dev/change/closed/change-0ba10345-provider-context-window.md (FR-04)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: no existing assertion changes. If an existing assertion expects a tool result followed directly by an operator message in a request, stop (stop condition below)."
    - "Docstrings and comments of changed code name change-16b7d8f8 and the FR id; the module docstring of context.py gains a change-16b7d8f8 paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-03 as written in change-16b7d8f8 rational.requirements, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 Add NO_REPLY = '(no reply: the reply ended after its tool results)' and a helper applied in build between _paired and _merged: history = _merged(_answered(_paired(...))) or an equivalent order. For each entry whose message has role tool and whose next entry's message has role user, insert after it the entry (event, message) with message {'role': 'assistant', 'content': NO_REPLY} and an event {'type': 'message', 'role': 'assistant', 'content': NO_REPLY, 'time': <time of the tool event before it>, <a marker key>: True}. Nothing is inserted after a tool message that is last or is followed by any other role. build does not modify the events it is given."
      - "FR-02 In build's cut loop, an entry with the marker is skipped like a role tool entry (the cut never stops on it). In assemble, an entry with the marker before cut gives no summary line. _merged, decision_prefixes, _paired and summary_line keep their behaviour for all other entries."
      - "FR-03 dev/design/design-7d400678-web-gui.md: in §8.2, after the sentence on merged operator messages in the paragraph 'Context window and request', add: 'An operator message that follows a tool result directly (a reply that failed after its tool round) is preceded in the request by one assistant message stating that no reply was given, because some chat templates check alternation without tool calls and results (change-16b7d8f8).' Add Version History row '| 1.16 | 2026-12-17 | §8.2 placeholder assistant message after an unanswered tool round (change-16b7d8f8; live check LC4-02) |' and update the document's version line if it has one. No other design text."
    technical:
      language: "Python; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat/"]

design:
  architecture: "No new module. One helper and one constant in chat/context.py; two conditions in build."
  components:
    - name: "_answered (or equivalent name)"
      type: "Python function (ai/webui/src/chat/context.py)"
      purpose: "Insert the NO_REPLY placeholder after a tool result that is followed directly by an operator message"
      interface:
        inputs: [{ name: "history", type: "list[tuple[dict, dict]]", description: "(event, message) pairs after _paired" }]
        outputs: { type: "list[tuple[dict, dict]]", description: "the same pairs with placeholders inserted" }
        raises: []
      logic: ["see FR-01"]
  dependencies:
    internal: ["chat.context"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): events user, assistant with one tool call, its tool result, error event, user", expected: "request roles after the system messages: user, assistant (tool_calls), tool, assistant with content NO_REPLY, user; the events list is unchanged (deep copy compare)" }
    - { scenario: "T2 (FR-01): user, assistant with a tool call and no stored result, user", expected: "user, assistant (tool_calls), tool (MISSING_RESULT), assistant (NO_REPLY), user" }
    - { scenario: "T3 (FR-01): a complete tool round (user, assistant tool call, tool, assistant answer), then user", expected: "no NO_REPLY message" }
    - { scenario: "T4 (FR-01): user, assistant tool call, tool (last event; round in progress)", expected: "the request ends with the tool message; no NO_REPLY" }
    - { scenario: "T5 (FR-01, change-0ba10345 FR-04): user, assistant tool call, tool, user A, error event, user B", expected: "one NO_REPLY before one merged operator message 'A', blank line, 'B'" }
    - { scenario: "T6 (FR-01, change-fba779c0): user, tool result without its call, user", expected: "no tool message and no NO_REPLY; the two operator messages merged" }
    - { scenario: "T7 (FR-02): T1 followed by a long assistant answer and a long last operator message, window small enough that the first tool round is summarised", expected: "no NO_REPLY message in the request and no summary line containing NO_REPLY; no tool message without its call; the last operator message stays a message" }
    - { scenario: "T8 (FR-01): a test helper that applies the Mistral template rule (leave out role tool messages and assistant messages with tool_calls; the remaining non-system messages must alternate starting with user) to the request of the solax-modbus sequence of issue-16b7d8f8 test_data (user, assistant tool call, tool, error, user)", expected: "passes after the change; the same helper fails on the request built without the placeholder (assert in the test by building the message list without the helper, or document the expected failure in a comment)" }
  edge_cases:
    - "Two tool results of one assistant message followed by an operator message: one NO_REPLY after the second result."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T8 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (N1) the helper not applied: T1, T2 and T8 fail. (N2) a placeholder also after a last tool message: T4 fails. (N3) a placeholder also before an assistant message: T3 fails. (N4) the cut may stop on the placeholder: T7 fails. (N5) the placeholder gives a summary line: T7 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-16b7d8f8-chat-tool-round-alternation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, docs(dev) for the design text, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-01, FR-02)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-03 only)" }
    - { path: "tests/webui/", content: "added T1 to T8 (in tests/webui/test_webui_chat_services.py or a new tests/webui/test_webui_chat_alternation.py)" }
    - path: "dev/reports/report-16b7d8f8-chat-tool-round-alternation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, T1 to T8, N1 to N5); 4.0 Governance checks; 5.0 Deviations;
        6.0 Observations; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0. Complete in one commit: no
        placeholders.

success_criteria:
  - "FR-01 to FR-03 met; T1 to T8 pass; N1 to N5 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Live check finding LC4-02 (operator decision 2026-12-17: placeholder reply; LC4-01 not included). The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows (P02.10.1); then an operator live check in solax-modbus."
```

Copyright (c) 2026 William Watson. MIT License.
