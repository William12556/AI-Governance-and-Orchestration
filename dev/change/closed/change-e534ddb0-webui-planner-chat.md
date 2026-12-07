Created: 2026 December 4

```yaml
change_info:
  id: "change-e534ddb0"
  title: "Planner chat core, planner profile and chat region (work item 2b1)"
  date: "2026-12-04"
  status: "verified"  # operator approval 2026-12-04; implemented and merged 2026-12-06 (4280595); verified 2026-12-07 (audit-e534ddb0, remediation change-6f872f37)
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-e534ddb0"
    issue_iteration: 1
    prompt_ref: "prompt-e534ddb0"

source:
  type: "issue"
  reference: "issue-e534ddb0"
  description: "dev/task.md row 7d400678 work item 2b1; design-7d400678 v1.6."

scope:
  summary: >
    (A) stream() for OpenAI-compatible providers in ai/core/src/providers.py;
    complete() and the engine unchanged. (B) The governance model's planner
    profile, ai/governance/software-engineering/planner-profile.yaml
    (approved text), loaded and validated by the GUI. (C) Chat services:
    sessions in ai/chat/sessions/ (append-only JSON lines and an index),
    context block, read-only tools (MCP read-only tools, work_status,
    read_template, read_guide) with a round limit, the planner binding
    webui.planner, the model list. (D) Chat routes under /api/chat/ in the
    server, with chat.delta and chat.message events. (E) The chat region:
    session list with search, work-item status line, composer with model
    and profile pickers and context use, messages with collapsible
    reasoning, tool calls and statistics.
  affected_components:
    - { name: "providers", file_path: "ai/core/src/providers.py", change_type: "modify" }  # A
    - { name: "planner profile", file_path: "ai/governance/software-engineering/planner-profile.yaml", change_type: "add" }  # B
    - { name: "chat services", file_path: "ai/webui/src/chat/", change_type: "add" }  # B, C
    - { name: "server", file_path: "ai/webui/src/server.py", change_type: "modify" }  # D
    - { name: "chat region", file_path: "ai/webui/static/chat.js, app.js, app.css, index.html", change_type: "modify" }  # E
    - { name: "configuration template", file_path: "ai/engine/config.template.yaml", change_type: "modify" }  # webui.planner comment
    - { name: "tests", file_path: "tests/core/, tests/webui/", change_type: "add" }
    - { name: "governance", file_path: "ai/governance/software-engineering/governance.md, manifest.yaml", change_type: "modify" }  # planner after review: 12.17 (planner profile in the model folder, P10.6)
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["8.0", "9.1", "9.2", "10.4"] }
  out_of_scope:
    - "2b2: settings drawer (Profile, Model, Chat tabs), project profiles, Custom Parameters, model load and unload, reasoning level, message edit, delete, regenerate and copy"
    - "2c: proposal tools and cards; 2d: review card and approvals; FR-08-06 Summarise; session archive (increment 4)"
    - "Streaming for the Anthropic provider (listed, not usable without a key; FR-03-02)"

rational:
  problem_statement: "See issue-e534ddb0."
  proposed_solution: "Chat built on the shared provider and MCP client code, with sessions as project files and no model call for status."
  alternatives_considered:
    - "Planner binding under roles: rejected (design v1.6)"
  benefits:
    - "The operator can plan with the local or Mistral model in the GUI"
  risks:
    - "Provider differences in streaming; mitigated: a stub provider in tests and a live smoke by the operator"
    - "Secrets; mitigated: provider error text redacted, no key in sessions, a test per channel"

technical_details:
  current_behavior: "See issue-e534ddb0 behavior.actual."
  proposed_behavior: "See prompt-e534ddb0 FR-01 to FR-11."
  implementation_approach: "Claude Code cloud session per prompt-e534ddb0 after operator approval, on a session branch. The planner reviews; the operator checks the chat live in GTach with oMLX; merge fast-forward only. Verification audit (governance P02.10.1) by an independent session."
  code_changes:
    - { component: "providers", file: "ai/core/src/providers.py", change_summary: "A", functions_affected: ["OpenAICompatProvider.stream", "StreamEvent"] }
    - { component: "chat", file: "ai/webui/src/chat/*.py", change_summary: "B, C", functions_affected: ["sessions", "context", "tools", "runner", "profiles"] }
    - { component: "server", file: "ai/webui/src/server.py", change_summary: "D", functions_affected: ["create_app"] }
  interface_changes:
    - { interface: "ai/config.yaml webui.planner", change_type: "addition", details: "{provider, model}; optional", backward_compatible: "yes" }
    - { interface: "/api/chat/... endpoints; chat.delta, chat.message events", change_type: "addition", details: "design §5.2, §5.3", backward_compatible: "yes" }
    - { interface: "ai/chat/sessions/", change_type: "addition", details: "project data, ignored by git (governance 12.16 P10.2)", backward_compatible: "yes" }

dependencies:
  external: []

testing_requirements:
  test_approach: "pytest offline with a stub provider and a stub MCP client; aiohttp test utilities; static checks of the chat front end; no network or model."
  test_cases:
    - "stream() event sequence from a recorded stream; complete() unchanged"
    - "Sessions append-only, index, crash-safe reading"
    - "Context block and size limit; tools read-only and round limit"
    - "Routes, events, secrets never in sessions or responses"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers on dev/ unchanged"
    - "Operator live check in GTach with the oMLX planner model"

implementation:
  effort_estimate: "6-8 hours"
  implementation_steps:
    - "Baseline; stream(); profile; sessions; context; tools; runner; routes; chat region; tests; mutations; report"
  rollback_procedure: "Revert the implementation commits."
  deployment_notes: "Projects add 'ai/chat/sessions/' to their .gitignore (governance P10.2) and may set webui.planner."

traceability:
  related_changes: ["change-b82c3087 (ai/chat/ project-owned)", "change-12dc7ae4 (server, events)"]
  related_issues: ["issue-e534ddb0"]

notes: "Under governance P02.11, the verification audit may raise only an unmet criterion, a regression or a defect introduced on the changed lines; at most one remediation round."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-04"
    changes: ["Approved by the operator on 2026-12-04, before implementation"]
  - version: "1.2"
    date: "2026-12-06"
    changes: ["Implemented per prompt-e534ddb0 (report-e534ddb0; merged 4280595, fast-forward). Operator live check in GTach 2026-12-06 with Magistral-Small-2509 on oMLX: two system messages accepted; native tool calls (work_status, MCP read); MCP filesystem started on first use with {PROJECT_ROOT}; result truncation; write request answered without a write; statistics from the usage chunk; context window 40,960 from oMLX; no separate reasoning from oMLX. Seen for 2b2: tokens/s on short tool-call messages is misleading (rate from the first token), and the context indicator estimated 2,392 tokens while the request used about 5,000 (tool schemas not counted). Governance 12.17 (planner profile in P10.6) and ai/core/README.md 1.5 by the planner"]
  - version: "1.3"
    date: "2026-12-07"
    changes: ["Status verified: audit-e534ddb0-verification-2026-12-06; F-01 (low), O-02 and O-03 remediated by change-6f872f37 (audit-6f872f37-verification-2026-12-07, no findings). Approver: operator, 2026-12-07"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
