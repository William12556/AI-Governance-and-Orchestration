Created: 2026 December 18

```yaml
change_info:
  id: "change-ad2cccfe"
  title: "_log_url returns '<url>' when a no-netloc URL has '?' or '#' before its last '@'"
  date: "2026-12-18"
  status: "verified"
  priority: "high"  # security-relevant; remediation round of change-ed2e387d
  iteration: 1
  coupled_docs:
    issue_ref: "issue-ad2cccfe"
    issue_iteration: 1
    prompt_ref: "prompt-ad2cccfe"

source:
  type: "issue"
  reference: "issue-ad2cccfe"
  description: "audit-ed2e387d F-01; remediation round of change-ed2e387d (P02.11)."

scope:
  summary: >
    In _log_url's no-netloc branch, when the URL has an '@' and its first '?'
    or '#' comes before its last '@', return '<url>'; otherwise keep the
    change-ed2e387d body. Tests cover '@' in a query and a fragment, and both
    live queries. Two existing R2 expectations change to '<url>' (planner
    permission).
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "modify" }
  affected_designs: []
  out_of_scope:
    - "audit-ed2e387d O-03 (open_review and archive time-of-check window; recorded as deferred)"
    - "The netloc branch; ';' parameters"

rational:
  problem_statement: "See issue-ad2cccfe."
  proposed_solution: "Requirements FR-01 and FR-02 below."
  requirements:
    - id: "FR-01"
      finding: "audit-ed2e387d F-01"
      text: >
        _log_url, no-netloc branch: at = url.rfind('@'); cuts = the indexes
        of the first '?' and the first '#' that exist; if at != -1 and cuts
        and min(cuts) < at: return '<url>'. Otherwise the change-ed2e387d
        body (rsplit at the last '@', then cut '#' and '?'). The netloc
        branch and the exception fallback are unchanged.
    - id: "FR-02"
      finding: "audit-ed2e387d F-01, O-04"
      text: "Tests and mutations as in prompt-ad2cccfe."
  alternatives_considered:
    - "'<url>' for every no-netloc URL with '@': rejected; changes the outputs pinned by Q1 and R2 that hold no credential"
  benefits:
    - "No credential in the log URL for any no-netloc form tested by the audits"
  risks:
    - "Less detail in the DEBUG line for such malformed forms"

technical_details:
  current_behavior: "See issue-ad2cccfe behavior.actual."
  proposed_behavior: >
    'omlx.local/v1?u=a@b&token=s3cret', 'omlx.local/v1#a@b&token=s3cret',
    'omlx.local/v1?token=s3c@ret', 'user:s3cret@omlx.local/v1?u=a@b&token=s3cret',
    'user:pa?ss@127.0.0.1/v1' and 'user:pa#ss@127.0.0.1/v1' give '<url>';
    'user:s3cret@127.0.0.1/v1/models/m1', 'user:pa/ss@127.0.0.1/v1' and
    'http:/user:s3cret@127.0.0.1/v1' keep their current outputs.
  implementation_approach: "Claude Code cloud session per prompt-ad2cccfe; planner review; operator merge; verification audit closes the round."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "FR-01", functions_affected: ["_log_url"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests and DEBUG capture of both live queries; mutations (not committed)."
  test_cases:
    - "See prompt-ad2cccfe testing"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "1 hour"
  implementation_steps:
    - "Baseline; FR-01; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Included in the combined live check (log step with '@' in the query)."

traceability:
  related_changes: ["change-ed2e387d", "change-dc05ba17", "change-fede76db"]
  related_issues: ["issue-ad2cccfe"]

notes: "The defect came from the planner's FR-02 specification in change-ed2e387d, not from its implementation."

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-18"
    changes: ["Status approved by the operator"]
  - version: "1.2"
    date: "2026-12-18"
    changes: ["Verified: merged 555cb5a; audit-ad2cccfe-verification-2026-12-18; live check report-7d400678-live-check-five-changes"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
