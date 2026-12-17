Created: 2026 December 17

```yaml
change_info:
  id: "change-16b7d8f8"
  title: "Placeholder assistant message in the chat request between a tool result and a following operator message"
  date: "2026-12-17"
  status: "verified"  # operator approval 2026-12-17; merged a8d34d8; verified (audit-16b7d8f8) with remediation change-c618f79d; live check 2026-12-17
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-16b7d8f8"
    issue_iteration: 1
    prompt_ref: "prompt-16b7d8f8"

source:
  type: "issue"
  reference: "issue-16b7d8f8"
  description: "Live check finding LC4-02 (report-7d400678-live-check-changes-e-d §4.0); operator decision 2026-12-17: placeholder reply, LC4-02 only."

scope:
  summary: >
    context.build inserts one assistant message with fixed text between a
    tool result and an operator message that follows it directly, in the
    request only. The placeholder is summarised together with its tool
    round and gives no summary line. design-7d400678 §8.2 states the rule.
  affected_components:
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§8.2", "Version History"] }
  out_of_scope:
    - "LC4-01 (the Model tab does not re-render on an engine state change): dev/task.md"
    - "The summarisation cut leaving an assistant message first after the system messages (issue technical_notes; pre-existing, not observed)"
    - "Any change to the session file, the runner or the tool round handling"
    - "Provider-specific requests: the placeholder is sent to every provider"

rational:
  problem_statement: "See issue-16b7d8f8."
  proposed_solution: "Requirements FR-01 to FR-03 below."
  requirements:
    - id: "FR-01"
      finding: "LC4-02"
      text: >
        In the request messages built by context.build, a role tool message
        (stored result or MISSING_RESULT placeholder) that is followed
        directly by a role user message is followed by one assistant
        message whose content is NO_REPLY = '(no reply: the reply ended
        after its tool results)'. No placeholder is added when a tool
        message is the last message (a tool round in progress) or is
        followed by an assistant message. The session file is not changed.
    - id: "FR-02"
      finding: "LC4-02"
      text: >
        When build summarises, a NO_REPLY placeholder is replaced together
        with the tool round before it (the cut never stops on it) and gives
        no summary line. FR-04 of change-0ba10345 (merge of adjacent
        operator messages) and the rule that no tool result is sent without
        its call are unchanged.
    - id: "FR-03"
      finding: "LC4-02"
      text: >
        design-7d400678 §8.2: the paragraph 'Context window and request'
        gains one sentence stating FR-01; Version History row 1.16.
  alternatives_considered:
    - "Drop an unanswered tool round from the request: rejected by the operator; the model would lose the tool results (for example a recorded proposal)"
    - "Merge the operator message into the tool result: rejected; changes the meaning of a tool result"
    - "Apply only for kind omlx: rejected; the Mistral API accepts the placeholder, and one rule is simpler"
  benefits:
    - "A session continues on oMLX after a reply that failed after its tool round"
  risks:
    - "The model sees a fixed assistant text it did not write; the text states that no reply was given"

technical_details:
  current_behavior: "See issue-16b7d8f8 behavior.actual."
  proposed_behavior: "FR-01 to FR-03 above; precisions in prompt-16b7d8f8."
  implementation_approach: "Claude Code cloud session per prompt-16b7d8f8 on a session branch; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "chat context", file: "ai/webui/src/chat/context.py", change_summary: "FR-01, FR-02", functions_affected: ["build", "new helper after _paired"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests of build, including a helper that applies the alternation rule of the Mistral chat template; mutations (not committed)."
  test_cases:
    - "See prompt-16b7d8f8 testing.unit_tests T1 to T8"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed"

implementation:
  effort_estimate: "one hour"
  implementation_steps:
    - "Baseline; context (FR-01, FR-02); design text (FR-03); tests T1 to T8; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus; live check: a session with a failed reply after a tool call continues on oMLX."

traceability:
  related_changes: ["change-0ba10345", "change-6f872f37", "change-fba779c0"]
  related_issues: ["issue-16b7d8f8", "issue-0ba10345"]

notes: "Small follow-up of change-0ba10345 FR-04 (live check 2026-12-17)."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status approved (operator, 2026-12-17)"]
  - version: "1.2"
    date: "2026-12-17"
    changes: ["Status verified: audit-16b7d8f8-verification-2026-12-17; its F-01, F-02 and O-07 remediated by change-c618f79d (audit-c618f79d), which also covers the out_of_scope summarisation case by operator decision; operator live check passed (report-7d400678-live-check-lc4-02). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
