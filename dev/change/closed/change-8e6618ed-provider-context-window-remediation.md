Created: 2026 December 16

```yaml
change_info:
  id: "change-8e6618ed"
  title: "Remediation of change-0ba10345: no exception text in the Models API failure log, key checked, redirects refused, one summary line per merged message, template comments, tests"
  date: "2026-12-16"
  status: "verified"  # operator decisions 2026-12-16 (round scope and Magistral window); merged f8074d1; verified (audit-8e6618ed); live check 2026-12-17
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-8e6618ed"
    issue_iteration: 1
    prompt_ref: "prompt-8e6618ed"

source:
  type: "issue"
  reference: "issue-8e6618ed"
  description: "audit-0ba10345 F-01 to F-05; remediation round of change-0ba10345 (P02.11; operator decisions 2026-12-16)."

scope:
  summary: >
    The Models API query refuses a key with a control character before it
    builds the header and logs failures without exception text (F-01). It
    refuses redirects (F-02). A merged operator message keeps one summary
    line per message (F-03). The template's per-model comments state that
    the entries are fallbacks, and the Magistral entries are 131,072 (F-04).
    Tests detect M1, M3, R4, R6 and E2 (F-05).
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "chat context", file_path: "ai/webui/src/chat/context.py", change_type: "modify" }
    - { name: "configuration template", file_path: "ai/engine/config.template.yaml", change_type: "modify" }
    - { name: "tests", file_path: "tests/engine/test_providers.py, tests/webui/", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "Window-cache and worker-thread tests (audit F-05 C1 to C5, C8): dev/task.md"
    - "Decision prefixes lost in summary lines (audit O-05, pre-existing)"
    - "governance.md context-window text (audit O-06)"
    - "The model_info cache bypass (audit O-04)"

rational:
  problem_statement: "See issue-8e6618ed."
  proposed_solution: "Requirements FR-01 to FR-05 below."
  requirements:
    - id: "FR-01"
      finding: "audit-0ba10345 F-01"
      text: >
        query_models_api_context_window returns None without a request when
        the key contains any character below U+0020 or U+007F, with the
        WARNING 'live context window query skipped for <model>: the key
        contains a control character'. A failure is logged as 'live context
        window query failed for <model>: <exception type name>' plus
        ' (HTTP <status>)' for an HTTPError; no exception text is logged.
    - id: "FR-02"
      finding: "audit-0ba10345 F-02"
      text: >
        The query uses an opener whose redirect handler refuses every
        redirect; a 3xx answer is a failure (None, FR-01 log line with the
        HTTP status). The key is sent only to the configured base_url.
    - id: "FR-03"
      finding: "audit-0ba10345 F-03"
      text: >
        A merged history entry keeps the events of all its messages; when it
        is summarised, each event gives its own summary line, in order. The
        request and the protection of the last operator message are
        otherwise unchanged.
    - id: "FR-04"
      finding: "audit-0ba10345 F-04; operator decision 2026-12-16"
      text: >
        ai/engine/config.template.yaml: the comments of the
        model_context_windows entries state that an entry is the fallback
        when the provider gives no live value and that the effective oMLX
        window is set in oMLX (max_context_window); the two Magistral-Small-2509
        entries become 131072. No other line changes.
    - id: "FR-05"
      finding: "audit-0ba10345 F-05"
      text: >
        Tests that fail under audit mutations M1 (last_user before the
        merge), M3 (decision prefix of a merged second message dropped), R4
        (headers logged at DEBUG), R6 (bearer from the secret instead of the
        client key, literal key) and E2 (legacy path without kind omlx).
  alternatives_considered:
    - "Replace repr(key) in the failure text as well: rejected; any other encoding of the key would still pass"
    - "Drop Authorization on a cross-origin redirect only: rejected; the Models API needs no redirect"
    - "Accept F-03: rejected by the operator"
  benefits:
    - "No key in any log for any key value; the key never leaves the configured endpoint; summaries keep every operator message"
  risks:
    - "A Models API behind a redirecting proxy gives no live window; the configuration fallback applies"

technical_details:
  current_behavior: "See issue-8e6618ed behavior.actual."
  proposed_behavior: "FR-01 to FR-05 above; precisions in prompt-8e6618ed."
  implementation_approach: "Claude Code cloud session per prompt-8e6618ed on a session branch; planner review; operator fast-forward merge; verification audit of the round (P02.10.1); operator live check in solax-modbus with change-0ba10345."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-01, FR-02", functions_affected: ["query_models_api_context_window"] }
    - { component: "chat context", file: "ai/webui/src/chat/context.py", change_summary: "FR-03", functions_affected: ["_merged", "build"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests with stubbed HTTP and real local HTTP servers for redirects; build tests; mutations (not committed)."
  test_cases:
    - "See prompt-8e6618ed testing.unit_tests H1 to H8"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed"

implementation:
  effort_estimate: "two hours"
  implementation_steps:
    - "Baseline; providers (FR-01, FR-02); context (FR-03); template (FR-04); tests (FR-05 and H1 to H8); mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Live check with change-0ba10345 in solax-modbus; set Magistral's max_context_window in oMLX if it is used."

traceability:
  related_changes: ["change-0ba10345"]
  related_issues: ["issue-8e6618ed", "issue-0ba10345"]

notes: "The remediation round of change-0ba10345 (P02.11: at most one). Change D (change-b5ecda1f) follows after its merge."

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial change record; approved under the operator decisions of 2026-12-16"]
  - version: "1.1"
    date: "2026-12-17"
    changes: ["Status verified: audit-8e6618ed-verification-2026-12-16 (no findings; O-01 to dev/task.md); closes the remediation round of change-0ba10345; operator live check passed (report-7d400678-live-check-changes-e-d). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
