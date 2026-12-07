Created: 2026 December 4

```yaml
issue_info:
  id: "issue-e534ddb0"
  title: "Web GUI work item 2b1: no planner chat"
  date: "2026-12-04"
  status: "closed"  # change-e534ddb0 verified 2026-12-07 (audit-e534ddb0, remediation change-6f872f37 audit-6f872f37)
  severity: "medium"
  type: "requirement_change"
  iteration: 1
  coupled_docs:
    change_ref: "change-e534ddb0"
    change_iteration: 1

source:
  origin: "requirement_change"
  description: >
    The chat region of the web GUI is empty. Work item 2b1 adds the planner
    chat core: streaming model replies, sessions, the context block,
    read-only tools, the governance model's planner profile (DEP-05) and
    the chat region (requirements-7d400678 FR-03; design-7d400678 v1.6 §8,
    §9.1, §9.2, §10.4, §14.0). dev/task.md row 7d400678.

affected_scope:
  components:
    - { name: "providers", file_path: "ai/core/src/providers.py" }
    - { name: "web GUI", file_path: "ai/webui/src/ (chat services and routes), ai/webui/static/ (chat region)" }
    - { name: "governance model", file_path: "ai/governance/software-engineering/planner-profile.yaml" }
  designs:
    - { design_ref: "design-7d400678 v1.6 §5.2, §5.3, §8.0, §9.1, §9.2, §10.4" }
  version: "main f252a56; governance 12.16"

behavior:
  expected: >
    The operator talks with the planner in the chat region: project, work
    item and new sessions; replies stream with reasoning, tool calls and
    statistics; the planner reads through read-only tools only; the
    governance model's planner profile is the default profile.
  actual: "The chat region shows only its heading."
  impact: "The GUI cannot be used for planning."
  workaround: "Claude Desktop as planner."

analysis:
  root_cause: "Not yet built (Phase 3 delivery plan)."
  technical_notes: >
    ai/core/src/providers.py offers complete() only (OpenAICompatProvider
    :157-164, AnthropicProvider :372-); make_provider builds providers from
    providers: or the legacy omlx: block; query_omlx_context_window exists.
    ai/core/src/mcp_client.py get_openai_tools(readonly=True) filters
    read-only tools. The default planner binding is webui.planner (design
    v1.6), not roles:, whose engine rules require worker and reviewer.

resolution:
  approach: "To be defined in change-e534ddb0."
  change_ref: "change-e534ddb0"

traceability:
  design_refs: ["design-7d400678 v1.6", "requirements-7d400678 v1.0 FR-03, DEP-05, CON-08, CON-09, NFR-02, NFR-05"]
  change_refs: ["change-e534ddb0"]

notes: "Operator decisions 2026-12-04: 2b split into 2b1 and 2b2; webui.planner; planner profile drafted by the planner and approved by the operator 2026-12-04."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-06"
    changes: ["Status resolved: change-e534ddb0 implemented and merged (4280595, fast-forward); verification audit open"]
  - version: "1.2"
    date: "2026-12-07"
    changes: ["Status closed: change-e534ddb0 verified by audit-e534ddb0-verification-2026-12-06 with its remediation change-6f872f37 (audit-6f872f37-verification-2026-12-07). Approver: operator, 2026-12-07"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
