Created: 2026 December 22

```yaml
change_info:
  id: "change-9dac8a16"
  title: "Web GUI RC1, remediation of the four audits of 2026-12-22"
  date: "2026-12-22"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-9dac8a16"
    issue_iteration: 1
    prompt_ref: "prompt-9dac8a16"

source:
  type: "issue"
  reference: "issue-9dac8a16"
  description: "Findings of audit-6a18c2a1, audit-3da86f31, audit-a0ffeb1d and audit-a4efecdd."

scope:
  summary: >
    No entry of an audit report disappears silently, and only the GUI and the
    engine's archive step write audit records. The Engine screen, the Git
    diff, the guides and the trace follow no links. Keys do not reach the
    Settings screen, a log or a trace file. A GET from another origin is
    refused. Engine runs and test runs exclude each other in both
    directions. The suite runs with Python 3.11.
  affected_components:
    - { name: "audits, git, logs, tests, trace services", file_path: "ai/webui/src/services/", change_type: "modify" }
    - { name: "security middleware", file_path: "ai/webui/src/security.py", change_type: "modify" }
    - { name: "binding, tools, proposals, runner", file_path: "ai/webui/src/chat/", change_type: "modify" }
    - { name: "engine, tests, logs, settings, items plugins", file_path: "ai/webui/src/plugins/", change_type: "modify" }
    - { name: "plain file reads", file_path: "ai/core/src/plainfiles.py", change_type: "add" }
    - { name: "engine control, scope, providers", file_path: "ai/core/src/", change_type: "modify" }
    - { name: "orchestrator, engine-mcp", file_path: "ai/engine/", change_type: "modify" }
    - { name: "guides, core README", file_path: "ai/webui/doc/guide-webui.md, ai/engine/doc/guide-engine-operations.md, ai/core/README.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "modify" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.29", sections: ["§6.0", "§7.5", "§7.8", "§7.9", "§7.11", "§9.1"] }
  out_of_scope:
    - "A credential that stands as a path segment of a base_url: it cannot be told from an address; the guide says that keys belong in the key settings"
    - "audit-6a18c2a1 O-04, O-05; audit-3da86f31 O-01, O-03, O-05; audit-a0ffeb1d O-05 to O-08; audit-a4efecdd F-02: recorded in dev/task.md"
    - "The low items of the four implementation reports (§6.0) that the audits marked 'no action'"

rational:
  problem_statement: "See issue-9dac8a16."
  proposed_solution: "FR-01 to FR-09 below; precisions in prompt-9dac8a16."
  requirements:
    - id: "FR-01"
      finding: "audit-a0ffeb1d F-01 (medium, security-relevant), F-04; audit-6a18c2a1 O-02, O-03 (security-relevant)"
      text: "Every text of an engine audit report that is not a known 'No findings' entry appears in the report view, and an empty report is not shown as an audit without findings. Every entry of a T08 findings block is listed. Two findings never share a disposition. Every listed finding can receive one."
    - id: "FR-02"
      finding: "audit-6a18c2a1 F-01 (security-relevant)"
      text: "The engine's worker cannot write, move or delete anything in ai/workspace/audit/, also not in a free-text run, unless the T03 prompt's deliverables name the file."
    - id: "FR-03"
      finding: "audit-a0ffeb1d F-02, O-03, O-04; audit-3da86f31 O-02 (security-relevant)"
      text: "The Engine screen, the diff of an untracked file, the guides and trace rendering follow no symbolic link; one set of functions decides this for the core and the GUI."
    - id: "FR-04"
      finding: "audit-3da86f31 F-02; audit-a0ffeb1d O-01 = audit-ad2cccfe O-01 (security-relevant)"
      text: "Neither a screen nor a log line shows userinfo, a query, a fragment or a ';' parameter of a base_url. A base_url without a host part is not shown."
    - id: "FR-05"
      finding: "audit-3da86f31 F-03 (security-relevant)"
      text: "Rendering a session to the trace replaces the keys of the configured providers, and the confirmation says that other secrets typed into the chat are kept."
    - id: "FR-06"
      finding: "audit-a0ffeb1d O-02 = audit-9d647a8e F-07 (security-relevant)"
      text: "A GET below /api/ that a browser sends from another origin or site is refused."
    - id: "FR-07"
      finding: "audit-a0ffeb1d F-03, F-06"
      text: "A test run does not start while an engine run is being launched or is live, and the reverse. engine-mcp's stop_engine uses the common liveness rule."
    - id: "FR-08"
      finding: "audit-3da86f31 F-01 (medium)"
      text: "All Python files compile and the full suite passes with Python 3.11 and with the newest version at hand."
    - id: "FR-09"
      finding: "audit-a0ffeb1d F-05, F-07; audit-a4efecdd F-01, O-01"
      text: "Small items: trailer lines with blanks before the colon are refused; the second path check of commit-first has a test; the provider status chip has a tip; a shipped run has the colour of a success in the work item details."
  alternatives_considered:
    - "Refusing to close a report with text in an unknown format: rejected; listing the text lets the operator dispose of it"
    - "Showing no path of a base_url at all: rejected; the path '/v1' tells the operator which endpoint is used"
    - "Marking the older findings as accepted: rejected; dev/README.md §7.0 asks for them to be closed, and each correction is small"
  benefits:
    - "The conditions of the release gate on findings can be met; what remains is the suite on macOS and the combined live check"
  risks:
    - "A model that writes an introduction into its audit report causes entries of unknown severity, which the operator must dispose of"
    - "An engine log archive outside the project no longer appears in the run history (the Logs screen already leaves it out)"

technical_details:
  current_behavior: "See issue-9dac8a16 and the named audits."
  proposed_behavior: "FR-01 to FR-09 above."
  implementation_approach: "One Claude Code cloud session per prompt-9dac8a16; planner review; operator merge; one verification audit."
  code_changes:
    - { component: "audits.py", file: "ai/webui/src/services/audits.py", change_summary: "FR-01", functions_affected: ["engine_findings", "t08_findings", "finding_of", "check_ref"] }
    - { component: "scope.py, orchestrator.py", file: "ai/core/src/, ai/engine/src/", change_summary: "FR-02", functions_affected: ["check", "run_phase"] }
    - { component: "plainfiles.py, engine_control.py", file: "ai/core/src/", change_summary: "FR-03", functions_affected: ["open_plain", "plain_folder", "_log_files", "run_log", "_summarise", "_read_text"] }
    - { component: "engine routes, git.py, tools.py, trace.py", file: "ai/webui/src/", change_summary: "FR-03, FR-05", functions_affected: ["current_log", "LogFollower.poll_once", "diff", "guide_text", "write"] }
    - { component: "providers.py, binding.py", file: "ai/core/src/, ai/webui/src/chat/", change_summary: "FR-04", functions_affected: ["_log_url", "endpoint"] }
    - { component: "security.py", file: "ai/webui/src/security.py", change_summary: "FR-06", functions_affected: ["security_middleware"] }
    - { component: "tests.py, engine-mcp", file: "ai/webui/src/services/tests.py, ai/engine/mcp/server.py", change_summary: "FR-07", functions_affected: ["engine_running", "stop_engine"] }
  interface_changes: []

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per finding from the audits' probes, mutations, the suite with two Python versions, headless smoke."
  test_cases:
    - "See prompt-9dac8a16 testing.unit_tests R1 to R16"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes with Python 3.11 and a newer version, and on the operator's Mac; both checkers 0 errors; mutations killed"

implementation:
  effort_estimate: "one session"
  implementation_steps:
    - "FR-08; FR-01; FR-02; FR-03; FR-04; FR-05; FR-06; FR-07; FR-09; mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Combined RC1 live check."

traceability:
  related_changes: ["change-6a18c2a1", "change-3da86f31", "change-a0ffeb1d", "change-a4efecdd"]
  related_issues: ["issue-9dac8a16"]

notes: "Remediation round of the RC1 queue of 2026-12-22 (dev/README.md §7.1 rule 3)."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Approved by the operator, including the low findings of FR-01, FR-07 and FR-09"]
  - version: "1.2"
    date: "2026-12-22"
    changes: ["FR-02: test_a3_same_task_without_the_audit_index may change, so that free-text runs are covered; approved by the operator"]
  - version: "1.3"
    date: "2026-12-28"
    changes: ["Status verified: audit-9dac8a16-verification-2026-12-22, findings closed by change-ee853b77; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
