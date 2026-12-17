Created: 2026 December 17

```yaml
change_info:
  id: "change-c618f79d"
  title: "Remediation of change-16b7d8f8: the summarisation cut stops only on an operator message; tests for two unanswered rounds and the tool-round merge rule"
  date: "2026-12-17"
  status: "verified"  # operator approval 2026-12-17; merged 73e7a17; verified (audit-c618f79d); live check 2026-12-17
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-c618f79d"
    issue_iteration: 1
    prompt_ref: "prompt-c618f79d"

source:
  type: "issue"
  reference: "issue-c618f79d"
  description: "audit-16b7d8f8 F-01 and F-02; remediation round of change-16b7d8f8 (P02.11); operator decision 2026-12-17: include the pre-existing assistant-first cut (audit O-07)."

scope:
  summary: >
    The summarisation cut in context.build stops only on an operator
    entry, so the request after the summary always continues with an
    operator message (F-01, O-07). Tests cover F-01 and O-07 with the
    alternation rule, two unanswered rounds, and _merged on a tool round
    directly (F-02). design-7d400678 §8.2 states the cut rule.
  affected_components:
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§8.2", "Version History"] }
  out_of_scope:
    - "A session whose first visible message is not an operator message (no cut)"
    - "LC4-01 and other entries of dev/task.md"
    - "Any change to _answered, _paired, _merged, summary_line or the session file"

rational:
  problem_statement: "See issue-c618f79d."
  proposed_solution: "Requirements FR-01 to FR-03 below."
  requirements:
    - id: "FR-01"
      finding: "audit-16b7d8f8 F-01; O-07 (operator decision 2026-12-17)"
      text: >
        In build's cut loop the cut, after each step, moves past every
        entry whose message role is not user, up to last_user. Every cut
        greater than 0 therefore stops on an operator entry, and the
        messages after the summary begin with an operator message. The
        protection of the last operator message, the summary lines
        (change-8e6618ed FR-03, change-16b7d8f8 FR-02) and the rule that no
        tool result is sent without its call are unchanged.
    - id: "FR-02"
      finding: "audit-16b7d8f8 F-02"
      text: >
        Tests: a session with two unanswered rounds gets two NO_REPLY
        messages and passes the alternation rule; _merged called directly
        on user, assistant (tool call), tool, user returns four entries;
        the comment of test_e7_tool_message_prevents_merge states that the
        NO_REPLY message separates the operator messages in the request.
    - id: "FR-03"
      finding: "audit-16b7d8f8 F-01"
      text: >
        design-7d400678 §8.2: one sentence on the cut rule after the
        change-16b7d8f8 sentence; Version History row 1.17.
  alternatives_considered:
    - "Skip an assistant tool-call entry only when its round ends in NO_REPLY (audit narrower remedy): rejected by the operator; leaves O-07"
    - "Rate F-01 low and defer it: rejected by the operator"
  benefits:
    - "No summarised request starts the counted messages with an assistant message"
  risks:
    - "The cut moves in larger steps (whole exchanges), so a summarised request can hold fewer recent messages than before"

technical_details:
  current_behavior: "See issue-c618f79d behavior.actual."
  proposed_behavior: "FR-01 to FR-03 above; precisions in prompt-c618f79d."
  implementation_approach: "Claude Code cloud session per prompt-c618f79d on a session branch; planner review; operator merge (CLAUDE.md §4.0); verification audit of the round (P02.10.1); operator live check in solax-modbus with change-16b7d8f8."
  code_changes:
    - { component: "chat context", file: "ai/webui/src/chat/context.py", change_summary: "FR-01", functions_affected: ["build"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests of build with mistral_alternation over fixed and seeded sequences; mutations (not committed)."
  test_cases:
    - "See prompt-c618f79d testing.unit_tests R1 to R7"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed"

implementation:
  effort_estimate: "one hour"
  implementation_steps:
    - "Baseline; context (FR-01); tests (FR-02, R1 to R7); design text (FR-03); mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Live check with change-16b7d8f8 in solax-modbus."

traceability:
  related_changes: ["change-16b7d8f8"]
  related_issues: ["issue-c618f79d", "issue-16b7d8f8"]

notes: "The remediation round of change-16b7d8f8 (P02.11: at most one). It also covers the case change-16b7d8f8 excluded (its out_of_scope entry and issue-16b7d8f8 technical_notes), by operator decision 2026-12-17."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status approved (operator, 2026-12-17)"]
  - version: "1.2"
    date: "2026-12-17"
    changes: ["Status verified: audit-c618f79d-verification-2026-12-17 (F-01 info, O-02 to dev/task.md); closes the remediation round of change-16b7d8f8; operator live check passed (report-7d400678-live-check-lc4-02). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
