Created: 2026 December 12

```yaml
change_info:
  id: "change-c797fb0f"
  title: "Remediation of change-9796bd57: heading not sticky in a low details area, heading errors in view, picker error kept, git locale, rejection validated before it is recorded"
  date: "2026-12-12"
  status: "verified"  # operator approval 2026-12-12; merged 4da1ea0; verified (audit-c797fb0f); live check 2026-12-16
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-c797fb0f"
    issue_iteration: 1
    prompt_ref: "prompt-c797fb0f"

source:
  type: "issue"
  reference: "issue-c797fb0f"
  description: "audit-9796bd57 F-01 to F-05 and O-05; remediation round of change-9796bd57 (operator decision 2026-12-12)."

scope:
  summary: >
    The details heading stops being sticky when the details area is lower
    than 160 px (F-01). The error and result notes of the heading's actions
    are shown in the heading (F-02). A refused model change keeps its error
    unless it was refused while a reply ran, and then until that reply ends
    (F-03). The missing-repository test runs git with the C locale (F-04).
    The --chmin test checks its value (F-05). A rejection is refused before
    it is recorded when its reply's model is not usable (O-05). Design
    v1.13 records F-01 and O-05.
  affected_components:
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "Documents", file_path: "ai/webui/src/plugins/docs/screen.js", change_type: "modify" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "services", file_path: "ai/webui/src/services/status.py, ai/webui/src/services/items.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.3"] }
  out_of_scope:
    - "Other screens' layout; the divider's range"
    - "M6, L-15, L-07, R-01 to R-03; audit-81d5b289 F-01, F-02"

rational:
  problem_statement: "See issue-c797fb0f."
  proposed_solution: "Requirements FR-01 to FR-06 below; design-7d400678 v1.13."
  requirements:
    - id: "FR-01"
      finding: "audit-9796bd57 F-01"
      text: >
        When the details area of a fill screen (Documents, Work items) is
        lower than 160 CSS px, its heading (.dhead) is not sticky and
        scrolls with the content; at 160 px and above it stays sticky as
        now. The rule must not change the height of a details area that is
        not split.
    - id: "FR-02"
      finding: "audit-9796bd57 F-02"
      text: >
        For a proposed new document in Documents, the error element and the
        result notes of the proposal's actions are in the details heading,
        below the action and reason rows. Revision proposals are unchanged.
    - id: "FR-03"
      finding: "audit-9796bd57 F-03"
      text: >
        chat.js: a 'Model: ' error of a refused picker change is marked for
        clearing only when the session view had a running reply when the
        save was refused; it is then cleared at the first render of that
        session without a running reply. A refusal without a running reply
        keeps its error until the next action that clears the composer
        error (as before change-9796bd57).
    - id: "FR-04"
      finding: "audit-9796bd57 F-04"
      text: >
        status.git_info runs 'git rev-parse --is-inside-work-tree' with
        LC_ALL=C and LANGUAGE=C, so 'not a git repository' is git's English
        text in any locale. run_git gains an optional environment addition;
        other calls are unchanged.
    - id: "FR-05"
      finding: "audit-9796bd57 F-05"
      text: >
        The app.css test asserts --chmin equal to 52px, with the reason
        (head, divider and borders) in a comment.
    - id: "FR-06"
      finding: "audit-9796bd57 O-05"
      text: >
        runner.reject resolves and validates the model and profile of the
        reply it will start before it appends the rejected decision; when
        the reply cannot start for that reason it returns the same 400 as
        start() and records nothing. The rejection then works from Documents
        and the chat alike.
  alternatives_considered:
    - "F-01: a minimum details height that limits the divider: rejected; changes split.js and the divider's range"
    - "F-01: only the action row sticky: rejected; the row alone can still fill a very low area"
    - "O-05: disable Send rejection in Documents: rejected; Documents does not know the session's model, and the server check covers both screens"
  benefits:
    - "Details readable at every divider position; visible action errors; a refusal reason kept; accurate git message in any locale; no rejection without its reply"
  risks:
    - "In a details area under 160 px, the proposal's actions scroll away with the content; accepted: the area is too low to show both"

technical_details:
  current_behavior: "See issue-c797fb0f behavior.actual."
  proposed_behavior: "FR-01 to FR-06 above; precisions in prompt-c797fb0f."
  implementation_approach: "Claude Code cloud session per prompt-c797fb0f on a session branch; planner review; operator fast-forward merge; verification audit of the remediation (P02.10.1); operator live check in solax-modbus with the other increment 3 changes before closure of change-9796bd57 and this change."
  code_changes:
    - { component: "styles", file: "ai/webui/static/app.css", change_summary: "FR-01 container query on the split details area", functions_affected: [] }
    - { component: "Documents", file: "ai/webui/src/plugins/docs/screen.js", change_summary: "FR-02 err and notes in the head part", functions_affected: ["proposalTools", "drawProposed"] }
    - { component: "chat", file: "ai/webui/static/chat.js", change_summary: "FR-03 modelError only for a refusal during a reply", functions_affected: ["modelSel change handler", "renderView"] }
    - { component: "status", file: "ai/webui/src/services/status.py", change_summary: "FR-04 C locale", functions_affected: ["git_info"] }
    - { component: "items", file: "ai/webui/src/services/items.py", change_summary: "FR-04 optional env for run_git", functions_affected: ["run_git"] }
    - { component: "runner", file: "ai/webui/src/chat/runner.py", change_summary: "FR-06 validate before decide", functions_affected: ["reject"] }
  interface_changes:
    - "run_git(project_root, *args, env=None)"

dependencies:
  external: []

testing_requirements:
  test_approach: "Server unit tests (reject, git_info environment); static structural checks of the front-end files; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-c797fb0f testing.unit_tests D1 to D7"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; operator live check"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; design v1.13; server (FR-04, FR-06); styles and Documents (FR-01, FR-02); chat (FR-03); tests (FR-05 and new); smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "The Change C steps of the increment 3 live check checklist, with the additions for this remediation."

traceability:
  related_changes: ["change-9796bd57"]
  related_issues: ["issue-c797fb0f", "issue-9796bd57"]

notes: "The remediation round of change-9796bd57 (P02.11: at most one)."

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status verified: audit-c797fb0f-verification-2026-12-13 (F-01 accepted at the live check; F-02, F-03 to dev/task.md); closes the remediation round of change-9796bd57; operator live check passed (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
