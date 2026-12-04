Created: 2026 December 4

```yaml
issue_info:
  id: "issue-b82c3087"
  title: "Web GUI work item 2a: no template metadata, ai/chat/ not project-owned, no Documents screen"
  date: "2026-12-04"
  status: "closed"  # change-b82c3087 verified 2026-12-04
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-b82c3087"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    Increment 2 of the web GUI (design-7d400678 v1.4 §14.0) needs the
    template metadata of the governance model (DEP-02), ai/chat/ declared
    project-owned (DEP-03) and a read-only Documents screen (FR-05-02)
    before the chat and proposals can be built. dev/task.md row 7d400678,
    work item 2a; also takes the Work items table header defect recorded
    for increment 2.

affected_scope:
  components:
    - { name: "manifest", file_path: "ai/governance/software-engineering/manifest.yaml, ai/core/src/manifest.py" }
    - { name: "propagation and release", file_path: "bin/propagate.sh, bin/release.sh" }
    - { name: "web GUI", file_path: "ai/webui/src/services/, ai/webui/src/plugins/docs/, ai/webui/src/plugins/items/" }
  designs:
    - { design_ref: "design-7d400678 v1.4 §7.2, §9.1, §10.1, §14.0" }
  version: "main f51f443; governance 12.15"

behavior:
  expected: >
    The manifest describes each governance template (root, folder,
    generated fields, fields, groups, approval status) and the loader
    validates it; propagation and release never touch ai/chat/; the GUI
    lists every governance document and opens one in its YAML structure
    with generated fields marked; scrolled table rows do not show above
    the Work items header.
  actual: >
    None of these exist; the Work items table header lets scrolled rows
    show above it (operator check 2026-12-03).
  impact: "Work items 2b to 2d cannot build documents or show them."
  workaround: "Documents are read in an editor."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    Templates T03 to T08 in ai/governance/software-engineering/templates/
    hold a YAML skeleton and a JSON-Schema section. bin/propagate.sh
    is_declared (:193-199) lists project-owned paths; its EXCLUDES
    (:178-190) and bin/release.sh's tar excludes (:70-80) do not name
    ai/chat/. Governance P10.2 holds the project .gitignore template.

resolution:
  approach: "To be defined in change-b82c3087."
  change_ref: "change-b82c3087"

traceability:
  design_refs: ["design-7d400678 v1.4", "requirements-7d400678 v1.0 FR-05-02, DEP-02, DEP-03"]
  change_refs: ["change-b82c3087"]

notes: "Operator decisions 2026-12-04: increment 2 split into 2a to 2d; template metadata rule of design v1.4 §14.0."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Status resolved: change-b82c3087 implemented and merged (61d87d8, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-04"
    changes: ["Status closed: change-b82c3087 verified (audit-b82c3087-verification-2026-12-04). affected_scope corrected to plugins/docs/ (audit O-01). Approver: operator, 2026-12-04"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
