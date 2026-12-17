Created: 2026 December 16

```yaml
change_info:
  id: "change-b5ecda1f"
  title: "Model tab with Planner, Worker and Reviewer sections; engine roles, default planner and context windows written to ai/config.yaml; provider state line; wider model picker"
  date: "2026-12-16"
  status: "verified"  # operator approval 2026-12-16; merged e4e784c; verified (audit-b5ecda1f); live check 2026-12-17
  priority: "medium"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-b5ecda1f"
    issue_iteration: 1
    prompt_ref: "prompt-b5ecda1f"

source:
  type: "issue"
  reference: "issue-b5ecda1f"
  description: "M6, L-15, R-06; model connections review R1, R2, R6; operator decisions 2026-12-16 (report-7d400678-model-connections-review §5.0; scope confirmed 2026-12-16)."

scope:
  summary: >
    A configuration writer edits only the lines of roles, webui.planner and
    context.model_context_windows in ai/config.yaml and checks the result
    before an atomic write (FR-01, FR-02). New routes read and write the
    roles, the default planner and a model's context window (FR-03 to
    FR-05). The drawer's Model tab gets Planner, Worker and Reviewer
    sections (FR-06), each with a provider state line (FR-07). The chat
    picker shows full model names (FR-08). Design v1.15 (FR-09).
  affected_components:
    - { name: "configuration writer", file_path: "ai/webui/src/services/config_writer.py", change_type: "add" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "binding", file_path: "ai/webui/src/chat/binding.py", change_type: "modify" }
    - { name: "routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "settings drawer", file_path: "ai/webui/static/chat-settings.js", change_type: "modify" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "styles", file_path: "ai/webui/static/app.css", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["7.11", "8.1", "16.0"] }
  out_of_scope:
    - "Shorter timeouts or a first-response bound (review R2: state line only)"
    - "A provider on/off switch; editing providers: (endpoints, keys)"
    - "The Settings screen and other ai/config.yaml keys (increment 4)"
    - "Engine roles on kind anthropic (not in the model list; hand edit)"
    - "R-01 to R-05"

rational:
  problem_statement: "See issue-b5ecda1f."
  proposed_solution: "Requirements FR-01 to FR-09 below; design-7d400678 v1.15."
  requirements:
    - id: "FR-01"
      finding: "R1; DP-02"
      text: >
        services/config_writer.py changes three kinds of value in the text of
        ai/config.yaml: roles.<worker|reviewer> {provider, model},
        webui.planner {provider, model}, and context.model_context_windows
        entries (set or remove). It changes or inserts only the lines of that
        value; every other line, comment and blank line stays byte for byte.
        A layout it cannot edit that way is refused with a message naming
        the key and the file is not written.
    - id: "FR-02"
      finding: "R1"
      text: >
        Before writing, the new text is parsed; the result must equal the old
        parsed configuration with exactly the intended change, the role
        providers must be defined under providers: (or omlx for the legacy
        block), and a context window must be a positive integer. The file is
        written atomically under writer.LOCK. A project without a roles:
        block gets one with both roles as currently resolved and the changed
        role; legacy omlx: keys stay unchanged.
    - id: "FR-03"
      finding: "M6; operator decision 2026-12-16"
      text: >
        GET /api/chat/roles returns the resolved worker and reviewer
        bindings, the default planner (webui.planner or the legacy default),
        whether roles come from roles: or the legacy block, and whether an
        engine run is in progress. POST /api/chat/roles {role, model} writes
        one role; refused with 409 while an engine run is in progress, 400
        for a model not usable in the current model list.
    - id: "FR-04"
      finding: "operator decision 2026-12-16"
      text: >
        POST /api/chat/planner-default {model} writes webui.planner; a usable
        listed model only. Existing sessions keep their model.
    - id: "FR-05"
      finding: "operator request 2026-12-16"
      text: >
        POST /api/chat/context-window {model, window} sets
        context.model_context_windows[<model id>] to window (positive
        integer) or removes the entry (window null). The value is the
        fallback after the provider's live value (change-0ba10345). Allowed
        during an engine run (the engine reads the configuration at start).
    - id: "FR-06"
      finding: "M6, L-15, R6"
      text: >
        The drawer's Model tab has three sections. Planner: the session's
        model (the chat picker's), its details (provider, kind, endpoint, key
        source, context window and source, roles), Load or Unload for kind
        omlx, and 'Use as default for new sessions' (FR-04). Worker and
        Reviewer: a model picker of usable listed models, the same details
        and load controls for the role's model, and Save (FR-03), disabled
        with a note while an engine run is in progress. Each section has a
        context window field with Save and Clear (FR-05). The tab no longer
        depends on the chat picker for Worker and Reviewer.
    - id: "FR-07"
      finding: "R2"
      text: >
        The model list records for each provider the time of its last check;
        each section shows its provider's state: reachable, or the error
        text, with that time, and the existing Refresh action. Timeouts are
        unchanged.
    - id: "FR-08"
      finding: "R-06"
      text: >
        The chat's model picker is wide enough for the longest listed model
        id within the composer's width, and every option carries the full id
        as its title.
    - id: "FR-09"
      finding: "design"
      text: "design-7d400678 v1.15 as given in prompt-b5ecda1f deliverable.design_text."
  alternatives_considered:
    - "A round-trip YAML library (ruamel.yaml): rejected for now; a new dependency (DP-02); the line edit with a semantic check covers the three keys"
    - "A separate Models screen: rejected by the operator (drawer Model tab)"
    - "Refuse a legacy project: rejected by the operator (roles: block created)"
  benefits:
    - "Engine roles, default planner and context windows set in the GUI; the tab's subject is always clear; provider problems visible before use; full model names readable"
  risks:
    - "Unusual YAML layouts (anchors, multi-line flow mappings, tabs) are refused rather than edited; the operator edits by hand"
    - "A configuration edited by hand while the drawer is open: the write is checked against the file as read under the lock, so a concurrent edit is either kept or the write is refused"

technical_details:
  current_behavior: "See issue-b5ecda1f behavior.actual."
  proposed_behavior: "FR-01 to FR-09 above; precisions in prompt-b5ecda1f."
  implementation_approach: "Claude Code cloud session per prompt-b5ecda1f on a session branch; planner review; operator fast-forward merge; verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "config writer", file: "ai/webui/src/services/config_writer.py", change_summary: "FR-01, FR-02", functions_affected: ["set_role", "set_planner_default", "set_context_window"] }
    - { component: "runner", file: "ai/webui/src/chat/runner.py", change_summary: "FR-03 to FR-05", functions_affected: ["roles", "set_role", "set_planner_default", "set_context_window"] }
    - { component: "binding", file: "ai/webui/src/chat/binding.py", change_summary: "FR-07 checked time", functions_affected: ["Providers._list"] }
    - { component: "routes", file: "ai/webui/src/server.py", change_summary: "FR-03 to FR-05 routes", functions_affected: ["_add_chat_routes"] }
    - { component: "drawer", file: "ai/webui/static/chat-settings.js", change_summary: "FR-06, FR-07", functions_affected: ["modelTab"] }
    - { component: "chat", file: "ai/webui/static/chat.js, ai/webui/static/app.css", change_summary: "FR-08", functions_affected: ["model picker"] }
  interface_changes:
    - "GET /api/chat/roles; POST /api/chat/roles, /api/chat/planner-default, /api/chat/context-window"
    - "GET /api/chat/models: each provider entry gains checked (ISO time)"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests of the configuration writer on fixture texts (byte comparison); route tests; static checks of the front end; headless browser smoke (not committed); mutations (not committed)."
  test_cases:
    - "See prompt-b5ecda1f testing.unit_tests G1 to G12"
  regression_scope: ["tests/webui", "tests/core", "tests/engine"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; operator live check"

implementation:
  effort_estimate: "one day"
  implementation_steps:
    - "Baseline; design v1.15; config writer and its tests; routes; drawer; picker; smoke; mutations; report"
  rollback_procedure: "Revert the implementation commits; ai/config.yaml files written by the GUI stay valid."
  deployment_notes: "Live check in solax-modbus: change the reviewer and back, set and clear a context window, set the default planner; compare git diff of ai/config.yaml (only the intended lines)."

traceability:
  related_changes: ["change-0ba10345"]
  related_issues: ["issue-b5ecda1f"]

notes: "Change D of the web GUI (option B of report-7d400678-model-connections-review); implemented after change-0ba10345 is merged."

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status approved (operator, 2026-12-16); implemented after the remediation round of change-0ba10345 (audit-0ba10345 F-01, F-02)"]
  - version: "1.2"
    date: "2026-12-17"
    changes: ["Status verified: audit-b5ecda1f-verification-2026-12-17 (F-01, F-02 low, F-03 info and O-01 to dev/task.md under P02.11); operator live check passed (report-7d400678-live-check-changes-e-d; LC4-01 to dev/task.md). Approver: operator, 2026-12-17"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
