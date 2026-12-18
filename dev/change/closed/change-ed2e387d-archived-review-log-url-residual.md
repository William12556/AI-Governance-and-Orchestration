Created: 2026 December 18

```yaml
change_info:
  id: "change-ed2e387d"
  title: "open_review refused for an archived session; _log_url cuts at the last '@' first; composer disabled style; test docstring"
  date: "2026-12-18"
  status: "verified"
  priority: "high"  # FR-02 closes a security-relevant item
  iteration: 1
  coupled_docs:
    issue_ref: "issue-ed2e387d"
    issue_iteration: 1
    prompt_ref: "prompt-ed2e387d"

source:
  type: "issue"
  reference: "issue-ed2e387d"
  description: "audit-dc05ba17 F-01, O-01, O-04, O-05; operator decision 2026-12-18 (final bundle)."

scope:
  summary: >
    open_review refuses an archived session with 409 before it writes, so no
    review (and no supersede) can enter an archived session. The profile
    rename or delete write stays, as a stated exception. _log_url's
    no-netloc branch keeps only the text after the last '@' of the whole URL
    before cutting query and fragment. The composer text area and pickers
    get a disabled style. The stale test docstring is corrected and its
    WARNING-only exception removed.
  affected_components:
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["§9.1", "Version History"] }
  out_of_scope:
    - "Disabling the Settings drawer's session saves while archived (audit-dc05ba17 O-03; the 409 text is accepted)"
    - "audit-d94195f2 I-01"

rational:
  problem_statement: "See issue-ed2e387d."
  proposed_solution: "Requirements FR-01 to FR-05 below."
  requirements:
    - id: "FR-01"
      finding: "audit-dc05ba17 F-01"
      text: >
        open_review calls _check_writable on the session returned by
        open_item, inside work() and before any read or write of reviews, so
        an archived session gives 409 'The session is archived; restore it
        first' and nothing is appended.
    - id: "FR-02"
      finding: "audit-dc05ba17 O-01"
      text: >
        _log_url, no-netloc branch: s = url.rsplit('@', 1)[-1]; then cut at
        the first '#' and the first '?'; return s. The netloc branch and the
        '<url>' fallback are unchanged. The outputs of the existing Q1 and Q2
        cases are unchanged.
    - id: "FR-03"
      finding: "audit-dc05ba17 O-04"
      text: >
        app.css: '.composer textarea:disabled,.ctool select:disabled{opacity:.65;cursor:not-allowed}'.
    - id: "FR-04"
      finding: "audit-dc05ba17 O-05"
      text: >
        tests/webui/test_webui_load_error_log.py: the module docstring no
        longer says the DEBUG line holds the userinfo; P1 checks all records
        for every input (the SCHEMELESS_USERINFO exception removed). This
        strengthens an existing assertion and is permitted by the planner.
    - id: "FR-05"
      finding: "audit-dc05ba17 F-01"
      text: >
        design-7d400678 v1.22, §9.1: the sentence 'Requests that write to an
        archived session are refused with 409 (change-dc05ba17).' becomes
        'Requests that write to an archived session are refused with 409,
        opening a review included; the exceptions are archive, restore and
        permanent delete, and a rename or delete of the session's profile,
        which keeps its profile reference valid (change-dc05ba17,
        change-ed2e387d).'
  alternatives_considered:
    - "Refuse profile rename or delete while an archived session uses the profile: rejected; a hidden session would block a project-wide action"
    - "Return '<url>' for any no-netloc URL with '@': rejected; it changes the outputs pinned by Q1"
  benefits:
    - "Archived sessions change only by the stated exceptions; no base_url credential in any log line; visible disabled state"
  risks:
    - "Opening a review for a reopened item whose session is archived needs a Restore first; the 409 text says so"

technical_details:
  current_behavior: "See issue-ed2e387d behavior.actual."
  proposed_behavior: "FR-01 to FR-05 above."
  implementation_approach: "Claude Code cloud session per prompt-ed2e387d; planner review; operator merge; verification audit; combined live check of change-fede76db, change-e7d4d183, change-d94195f2, change-dc05ba17 and this change."
  code_changes:
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-01", functions_affected: ["open_review"] }
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-02", functions_affected: ["_log_url"] }
    - { component: "styles", file: "ai/webui/static/app.css", change_summary: "FR-03", functions_affected: [] }
  interface_changes:
    - "POST /api/reviews: 409 for an archived session"

dependencies:
  external: []

testing_requirements:
  test_approach: "Route and unit tests; static CSS check; mutations (not committed)."
  test_cases:
    - "See prompt-ed2e387d testing"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "1 to 2 hours"
  implementation_steps:
    - "Baseline; FR-01 to FR-04; tests; FR-05; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagate to solax-modbus; included in the combined live check."

traceability:
  related_changes: ["change-dc05ba17"]
  related_issues: ["issue-ed2e387d"]

notes: "Final bundle before the combined live check (operator decision 2026-12-18)."

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged 8e9c1d7; audit-ed2e387d-verification-2026-12-18 (F-01 remediated by change-ad2cccfe, audit-ad2cccfe-verification-2026-12-18); live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
