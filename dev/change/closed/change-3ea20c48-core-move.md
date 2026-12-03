Created: 2026 December 3

```yaml
change_info:
  id: "change-3ea20c48"
  title: "Move shared engine modules to ai/core/src/ (web GUI work item 1a)"
  date: "2026-12-03"
  status: "verified"  # operator approval 2026-12-03; amendment 1 2026-12-03; implemented 2026-12-03 (c55dcf3); verified 2026-12-03 (audit-3ea20c48)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-3ea20c48"
    issue_iteration: 1
    prompt_ref: "prompt-3ea20c48"

source:
  type: "issue"
  reference: "issue-3ea20c48"
  description: "dev/task.md row 7d400678 work item 1a; design-7d400678 §13.0 v1.1; operator decisions 2026-12-03."

scope:
  summary: >
    (A) providers.py, mcp_client.py, manifest.py, stages.py, parser.py and
    scope.py move from ai/engine/src/ to ai/core/src/ by git mv, content
    unchanged. (B) orchestrator.py, approve.py and stages.py's script entry
    find ai/core/src through sys.path, as they find their own directory
    today. (C) engine-mcp runs ai/core/src/stages.py, or ai/engine/src/
    stages.py when the project has only the old one. (D) ai/core/
    requirements.txt holds the dependencies of the moved modules; ai/engine/
    requirements.txt includes it. (E) Tests find ai/core/src; test modules
    stay in tests/engine/. No behaviour change.
  affected_components:
    - { name: "shared modules", file_path: "ai/core/src/ (new), ai/engine/src/", change_type: "move" }
    - { name: "engine entry scripts", file_path: "ai/engine/src/orchestrator.py, ai/engine/src/approve.py", change_type: "modify" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py", change_type: "modify" }
    - { name: "requirements", file_path: "ai/core/requirements.txt (new), ai/engine/requirements.txt", change_type: "modify" }
    - { name: "tests", file_path: "tests/engine/conftest.py, test_runtime_hygiene.py, test_stages.py, test_engine_mcp.py", change_type: "modify" }
    - { name: "documents", file_path: "ai/core/README.md, ai/profiles/mistral_api.md, ai/profiles/mlx_devstral_magistral_heterogeneous.md, dev/design/design-ael-orchestrator.md", change_type: "modify" }  # planner after review: paths only
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["13.0"] }
  out_of_scope:
    - "docs.py, paths.py, atomic.py, engine_control.py (design-7d400678 §13.0 v1.1: created in the increment that first needs them)"
    - "providers.stream() and the manifest additions (increment 2 and later)"
    - "Python packaging; Overwatch; dev/smoke/"

rational:
  problem_statement: "See issue-3ea20c48."
  proposed_solution: "A plain move with the import path extended at the existing sys.path insertion points."
  alternatives_considered:
    - "Make ai/ a Python package: rejected; changes every entry point and the way projects run the engine"
    - "Move the tests to tests/core/: rejected for now; they also exercise orchestrator.py"
  benefits:
    - "1b can import shared code without importing the engine"
  risks:
    - "A missed import site fails at run time; mitigated: full suite, both checkers and an engine-mcp test"
    - "Projects not yet propagated; mitigated: engine-mcp fallback"

technical_details:
  current_behavior: "See issue-3ea20c48 behavior.actual."
  proposed_behavior: "Identical behaviour; the six modules are imported from ai/core/src/."
  implementation_approach: "Claude Code cloud session per prompt-3ea20c48 after operator approval, on a session branch. The planner reviews the branch and updates the path references in the documents listed under affected_components. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "moves", file: "ai/core/src/*.py", change_summary: "A", functions_affected: [] }
    - { component: "orchestrator", file: "ai/engine/src/orchestrator.py", change_summary: "B", functions_affected: ["module imports"] }
    - { component: "approve", file: "ai/engine/src/approve.py", change_summary: "B", functions_affected: ["module imports"] }
    - { component: "engine-mcp", file: "ai/engine/mcp/server.py", change_summary: "C", functions_affected: ["_task_document_error", "work_status"] }
  interface_changes:
    - { interface: "module location", change_type: "path", details: "ai/engine/src/<module>.py → ai/core/src/<module>.py for the six modules", backward_compatible: "engine-mcp: yes (fallback); direct script calls of ai/engine/src/stages.py: no" }

dependencies:
  external: []

testing_requirements:
  test_approach: "Full offline suite before and after; both checkers on dev/; existing tests updated for paths only; one new engine-mcp fallback test."
  test_cases:
    - "Full suite: same pass count as the baseline plus the new tests"
    - "engine-mcp with a project that has only ai/engine/src/stages.py, and with one that has ai/core/src/stages.py"
    - "No module in ai/core/src/ imports a module of ai/engine/ or ai/webui/"
  regression_scope: ["tests/engine", "tests/webui"]
  validation_criteria:
    - "git diff -M shows the six files as renames with 100% similarity"
    - "Both checkers on dev/: 0 errors, as at the baseline"

implementation:
  effort_estimate: "1-2 hours"
  implementation_steps:
    - "Baseline; git mv; sys.path insertions; engine-mcp fallback; requirements; test paths; new tests; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagation copies ai/ including ai/core/; no script change."

traceability:
  related_changes: ["change-14cf601f (component layout; ai/core/ reserved)"]
  related_issues: ["issue-3ea20c48"]

notes: "Abbreviated triple (operator decision 2026-11-30). Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-03"
    changes: ["Approved by the operator. Amendment 1 (operator decision 2026-12-03): manifest.py derives ENGINE_DIR from the ai/ folder (two lines, same value), because it resolved ai/engine/recipes/ relative to its own location (report-3ea20c48 v1.0 §1.0, §6.0 option a). Resumed on branch claude/inspiring-bardeen-2vjc04"]
  - version: "1.2"
    date: "2026-12-03"
    changes: ["Implemented in two sessions per prompt-3ea20c48 (report-3ea20c48 v1.1; merged c55dcf3, fast-forward). Planner path updates: ai/core/README.md 1.2, ai/engine/README.md 2.15, ai/profiles/mistral_api.md 1.5, ai/profiles/mlx_devstral_magistral_heterogeneous.md 1.6, design-ael-orchestrator 0.16; two report §6.0 items added to the dev/task.md post-release backlog"]
  - version: "1.3"
    date: "2026-12-03"
    changes: ["Status verified: audit-3ea20c48-verification-2026-12-03, no findings. Approver: operator, 2026-12-03"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
