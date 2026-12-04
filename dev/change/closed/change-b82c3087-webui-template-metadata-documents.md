Created: 2026 December 4

```yaml
change_info:
  id: "change-b82c3087"
  title: "Template metadata, ai/chat/ project-owned, read-only Documents screen (work item 2a)"
  date: "2026-12-04"
  status: "verified"  # operator approval 2026-12-04; implemented 2026-12-04 (61d87d8); verified 2026-12-04 (audit-b82c3087)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-b82c3087"
    issue_iteration: 1
    prompt_ref: "prompt-b82c3087"

source:
  type: "issue"
  reference: "issue-b82c3087"
  description: "dev/task.md row 7d400678 work item 2a; design-7d400678 v1.4."

scope:
  summary: >
    (A) manifest.yaml gains a documents: block for issue, change, prompt,
    test, result and audit, following the rule of design v1.4 §14.0; the
    manifest loader reads and validates it (optional key). (B)
    bin/propagate.sh treats ai/chat/ as declared project-owned (never
    copied over, never relocated); bin/release.sh excludes ai/chat/. (C)
    Documents service and core plugin: list every governance document of
    the kinds in documents:, open one in its YAML structure with groups
    and generated fields marked. (D) Work items: the document paths of the
    details panel open the document in the Documents screen; the table
    header no longer shows scrolled rows above it.
  affected_components:
    - { name: "governance manifest", file_path: "ai/governance/software-engineering/manifest.yaml", change_type: "modify" }  # A (documents: block only; version by the planner)
    - { name: "manifest loader", file_path: "ai/core/src/manifest.py", change_type: "modify" }  # A
    - { name: "propagation, release", file_path: "bin/propagate.sh, bin/release.sh", change_type: "modify" }  # B
    - { name: "documents service and plugin", file_path: "ai/webui/src/services/documents.py, ai/webui/src/plugins/docs/", change_type: "add" }  # C
    - { name: "Work items screen", file_path: "ai/webui/src/plugins/items/screen.js, ai/webui/static/app.css", change_type: "modify" }  # D
    - { name: "tests", file_path: "tests/core/, tests/webui/, tests/engine/test_bin_scripts.py", change_type: "add" }
    - { name: "governance", file_path: "ai/governance/software-engineering/governance.md", change_type: "modify" }  # planner after review: P10.2 .gitignore 'ai/chat/sessions/', P10.6 layout, version 12.16; manifest model.version 12.16
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.2", "9.1", "10.1"] }
  out_of_scope:
    - "Planner profile (2b); document writes, proposals, Edit directly (2c); approvals (2d)"
    - "Task register, help texts manifest blocks (increments 4, 5)"
    - "Creating ai/chat/ or any file in it"

rational:
  problem_statement: "See issue-b82c3087."
  proposed_solution: "Explicit metadata in the manifest, checked against the templates by a test; read-only document view on top of it."
  alternatives_considered:
    - "Derive the metadata from the templates at run time: rejected; design §10.1 keeps it in the manifest, and the test keeps both in step"
  benefits:
    - "2b to 2d build on validated metadata; the operator can read documents in the GUI"
  risks:
    - "Engine regressions from the loader change; mitigated: the key is optional and the full engine suite runs"
    - "Propagation regressions; mitigated: existing bin script tests plus new cases"

technical_details:
  current_behavior: "See issue-b82c3087 behavior.actual."
  proposed_behavior: "See prompt-b82c3087 FR-01 to FR-07."
  implementation_approach: "Claude Code cloud session per prompt-b82c3087 after operator approval, on a session branch. The planner reviews the branch and amends governance P10.2 and P10.6 (12.16) after review; the operator checks the Documents screen in GTach and merges fast-forward only. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "manifest loader", file: "ai/core/src/manifest.py", change_summary: "A", functions_affected: ["load_manifest", "Manifest (documents attribute)"] }
    - { component: "propagate", file: "bin/propagate.sh", change_summary: "B", functions_affected: ["is_declared", "EXCLUDES"] }
    - { component: "release", file: "bin/release.sh", change_summary: "B", functions_affected: ["tar excludes"] }
  interface_changes:
    - { interface: "manifest.yaml documents:", change_type: "addition", details: "optional block; loader validates it when present", backward_compatible: "yes" }
    - { interface: "GET /api/docs/, GET /api/docs/view?path=<project-relative path>", change_type: "addition", details: "read-only JSON; only listed documents are read (amendment 1)", backward_compatible: "yes" }

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest offline; metadata checked against the templates; loader validation cases; bin script cases in the existing harness; documents service on the fixture project; static screen checks."
  test_cases:
    - "Metadata equals the rule applied to each template"
    - "Loader: valid block; each invalid case named; manifest without documents: still loads"
    - "propagate.sh never copies over or relocates ai/chat/; release excludes it"
    - "Documents list and structured view; generated fields marked"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers on dev/ unchanged; bash -n on both scripts"
    - "Operator check in GTach: Documents lists the documents and opens one"

implementation:
  effort_estimate: "4-5 hours"
  implementation_steps:
    - "Baseline; manifest block and loader; scripts; documents service and plugin; Work items links and header; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Propagation of this release adds the manifest block; ai/chat/ is never written by propagation from then on."

traceability:
  related_changes: ["change-1577d969 (Work items)", "change-12dc7ae4 (plugins)"]
  related_issues: ["issue-b82c3087"]

notes: "Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Approved by the operator on 2026-12-04, before implementation"]
  - version: "1.2"
    date: "2026-12-04"
    changes: ["Amendment 1 (operator approval 2026-12-04): test_manifest_gates._write_manifest links the model's templates/ (report-b82c3087 v1.0 §5.0 option a); document view endpoint GET /api/docs/view?path= (design-7d400678 v1.5 §5.2). Resumed on branch claude/happy-clarke-1zmjr3"]
  - version: "1.3"
    date: "2026-12-04"
    changes: ["Amendment 2 (operator approval 2026-12-04): Documents plugin id docs, so its routes mount at /api/docs/ (report-b82c3087 v1.1 §5.0 item 6 option a); test_t10_routes may list the third screen. Resumed again on branch claude/happy-clarke-1zmjr3"]
  - version: "1.4"
    date: "2026-12-04"
    changes: ["Implemented in three sessions per prompt-b82c3087 with amendments 1 and 2 (report-b82c3087 v1.2; merged 61d87d8, fast-forward). Governance 12.16 (P10.2, P10.6) and manifest model.version 12.16 by the planner. Operator browser check in GTach 2026-12-04: Documents in the sidebar; list of active documents; a prose-format audit report opens with 'Parse error: no yaml block' shown as an error (cosmetic; noted for work item 2c, which changes the Documents screen). Open for 2c: a public parse-error helper in docs.py instead of the private one used by the documents service"]
  - version: "1.5"
    date: "2026-12-04"
    changes: ["Status verified: audit-b82c3087-verification-2026-12-04. F-01 (low, not security-relevant: a late view response can replace the selected document) disposed of per P02.11 and carried into work item 2c. Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
