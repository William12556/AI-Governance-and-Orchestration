Created: 2026 December 29

```yaml
change_info:
  id: "change-41d4378e"
  title: "Start the Project session of the web GUI new; the earlier conversation is archived"
  date: "2026-12-29"
  status: "approved"
  priority: "low"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-41d4378e"
    issue_iteration: 1
    prompt_ref: "prompt-41d4378e"

source:
  type: "issue"
  reference: "issue-41d4378e"
  description: "Operator request and operator decision (option A) of 2026-12-29."

scope:
  summary: >
    The header of the Project session offers Start new. After a confirmation
    the earlier conversation becomes an archived session named 'Project
    <date> <time>', and the Project session is empty again. The archived
    session is an ordinary one: Restore and Delete permanently work on it
    without a change. Start new is refused while a reply runs, while a
    proposal is pending or a review is open, and for an empty Project
    session. Archive and permanent delete of the Project session itself stay
    refused.
  affected_components:
    - { name: "session store", file_path: "ai/webui/src/chat/sessions.py", change_type: "modify" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py", change_type: "modify" }
    - { name: "server routes", file_path: "ai/webui/src/server.py", change_type: "modify" }
    - { name: "activity texts", file_path: "ai/webui/src/services/activity.py", change_type: "modify" }
    - { name: "help catalogue", file_path: "ai/webui/src/help-catalogue.yaml", change_type: "modify" }
    - { name: "chat region", file_path: "ai/webui/static/chat.js", change_type: "modify" }
    - { name: "web GUI guide", file_path: "ai/webui/doc/guide-webui.md", change_type: "modify" }
    - { name: "web GUI design", file_path: "dev/design/design-7d400678-web-gui.md", change_type: "modify" }
    - { name: "web GUI requirements", file_path: "dev/requirements/requirements-7d400678-web-gui.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/webui/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678", sections: ["header", "§5.2", "§7.3", "§8.0", "§9.1", "References", "Version History"] }
  out_of_scope:
    - "Start new for work item sessions and new sessions"
    - "Moving an archived conversation back into the Project session"
    - "Automatic archiving by age, size or message count"
    - "Renaming a session by the operator"
    - "Deleting the conversation without archiving it first"

rational:
  problem_statement: "See issue-41d4378e."
  proposed_solution: "Requirements FR-01 to FR-05 below."
  requirements:
    - id: "FR-01"
      finding: "issue-41d4378e (store)"
      text: >
        SessionStore.start_new_project() turns the Project session into an
        archived session of kind new. Under the store lock it renames
        project.jsonl to new-<8 hex>.jsonl with an unused id, appends one
        settings event {title: 'Project <YYYY-MM-DD HH:MM>', archived: true},
        and writes the index with the entry under the new id and without a
        Project entry. No earlier line of the file changes. If a step after
        the rename fails, index.json is removed, so that the next read
        rebuilds it from the files, and the error is raised.
    - id: "FR-02"
      finding: "issue-41d4378e (refusals)"
      text: >
        ChatService.start_new() applies the refusals of archive that concern
        the content: a running reply or action, a pending proposal, an open
        review (409 with the present texts). A Project session without a
        visible event is refused with 409 'The Project session is empty'.
        Each success publishes a state event of area chat. archive() and
        remove() of the Project session stay refused as they are.
    - id: "FR-03"
      finding: "issue-41d4378e (route)"
      text: >
        POST /api/chat/start-new {} returns {archived: <entry>}, the entry of
        the archived session. It runs under the existing security
        middleware. The Dashboard's Activity records 'Project session
        started new; the earlier one is archived as <id>'.
    - id: "FR-04"
      finding: "issue-41d4378e (front end)"
      text: >
        The conversation header shows Start new for the Project session when
        it has at least one visible event and no reply runs. It asks 'Start
        the Project session new? The present conversation moves to the
        archived sessions, where it can be opened, restored as an ordinary
        session or deleted.' and then shows the empty Project session. A
        refusal shows its reason in the composer error. The help catalogue
        has a tip for the button.
    - id: "FR-05"
      finding: "issue-41d4378e (documents)"
      text: >
        requirements-7d400678 v1.5 (FR-03-03), design-7d400678 v1.34 (§5.2,
        §7.3, §8.0, §9.1) and the web GUI guide (§15.0) describe the
        function. The design names this rename as the one exception to the
        rule that a session file is not renamed.
  alternatives_considered:
    - { option: "Delete the messages at once (option B)", reason_rejected: "The history is lost; operator decision 2026-12-29 for option A" }
    - { option: "Hide all messages with a delete event (option C)", reason_rejected: "The text stays in the file and cannot be restored in the GUI" }
    - { option: "Allow Archive for the Project session", reason_rejected: "An archived session with the id project is read-only and leaves the summary, Help and audit actions without a target" }
    - { option: "A changeable id for the Project session", reason_rejected: "Every caller that uses the fixed id 'project' would change; no benefit over a rename" }
    - { option: "Copy to a new file, then delete project.jsonl", reason_rejected: "Two states of the same conversation after an interruption; a rename is atomic" }
  benefits:
    - "A clean context for project-wide questions; the earlier conversation is kept until the operator deletes it"
    - "No new state: archive, restore, permanent delete and the read-only rule apply unchanged"
  risks:
    - risk: "The GUI is interrupted between the rename and the write of the index: the index still names the old Project entry, and the archived conversation is not listed"
      mitigation: "No message is lost. Deleting ai/chat/sessions/index.json with the GUI stopped rebuilds the index. The window is two small writes"
    - risk: "A restored conversation is a session of kind new: the first document accepted in it creates a work item and links the session to it, which the Project session never does"
      mitigation: "Stated in the design and the guide"
    - risk: "Custom Parameters, the tool round limit, the model and the profile of the old session do not carry over"
      mitigation: "Intended: the new Project session starts with the defaults, as FR-03-11 states for new sessions; stated in the guide"

technical_details:
  current_behavior: "See issue-41d4378e behavior.actual."
  proposed_behavior: "FR-01 to FR-05 above; precisions in prompt-41d4378e."
  implementation_approach: "Claude Code cloud session per prompt-41d4378e on a session branch; planner review; operator merge (CLAUDE.md §4.0); verification audit (P02.10.1); operator live check in solax-modbus."
  code_changes:
    - { component: "session store", file: "ai/webui/src/chat/sessions.py", change_summary: "FR-01", functions_affected: ["start_new_project (new)"] }
    - { component: "chat service", file: "ai/webui/src/chat/runner.py", change_summary: "FR-02", functions_affected: ["start_new (new)"] }
    - { component: "server routes", file: "ai/webui/src/server.py", change_summary: "FR-03", functions_affected: ["one POST route"] }
    - { component: "activity texts", file: "ai/webui/src/services/activity.py", change_summary: "FR-03", functions_affected: ["TABLE"] }
    - { component: "chat region", file: "ai/webui/static/chat.js", change_summary: "FR-04", functions_affected: ["renderHeadActions", "startNewAction (new)"] }
    - { component: "help catalogue", file: "ai/webui/src/help-catalogue.yaml", change_summary: "FR-04", functions_affected: ["controls: chat.start-new"] }
  data_changes:
    - "ai/chat/sessions/: project.jsonl is renamed to new-<8 hex>.jsonl by Start new; no new event type and no new setting key"
  interface_changes:
    - "POST /api/chat/start-new"

dependencies:
  external: []

testing_requirements:
  test_approach: "Store and service unit tests, route tests with the security middleware, static front-end checks, a headless browser smoke; mutations (not committed)."
  test_cases:
    - "See prompt-41d4378e testing.unit_tests V1 to V9 and smoke S1 to S4"
  regression_scope: ["tests/webui", "tests/engine", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; smoke steps pass"

implementation:
  effort_estimate: "half a day"
  implementation_steps:
    - "Baseline; store (FR-01); service (FR-02); route and activity text (FR-03); front end (FR-04); tests; documents (FR-05); mutations; smoke; report"
  rollback_procedure: "Revert the implementation commits. Conversations archived meanwhile stay valid sessions, because their files use the present format."
  deployment_notes: "Propagate to solax-modbus. Live check: start the Project session new, open and restore the archived one, delete it permanently; refusal with a pending proposal."

verification:
  implemented_date: ""
  implemented_by: ""
  verification_date: ""
  verified_by: ""
  test_results: ""

traceability:
  related_changes: ["change-d94195f2", "change-dc05ba17", "change-3a3db5d6"]
  related_issues: ["issue-41d4378e"]

notes: >
  Operator decision 2026-12-29: implementation now, after the tag
  v1.0.0-rc.1 and before the update from GitHub, which the operator had
  named on 2026-12-23 as the first change after RC1. If dev/README.md §7.0
  items 3 and 4 (freeze) apply to a release candidate, this approval is the
  exception for this change only.

version_history:
  - version: "1.0"
    date: "2026-12-29"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-29"
    changes: ["Status approved by the operator for implementation now; notes: order of work and freeze"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
