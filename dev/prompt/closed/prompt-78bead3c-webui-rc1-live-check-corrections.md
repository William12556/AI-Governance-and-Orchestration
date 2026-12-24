Created: 2026 December 24

```yaml
prompt_info:
  id: "prompt-78bead3c"
  task_type: "code_generation"
  source_ref: "change-78bead3c"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-24"
  iteration: 1
  coupled_docs:
    change_ref: "change-78bead3c"
    change_iteration: 1

context:
  purpose: >
    Correct the defects of the combined RC1 live check, so that the findings
    part of the RC1 release gate can be met.
  integration: >
    Base: a new session branch from origin/main with this prompt; run git
    fetch origin first. No other session changes code. Read first:
    dev/test/test-7d400678-live-check-rc1.md §12.0 and §12.1; the change
    record; the files in deliverable.files.
  knowledge_references:
    - "dev/change/change-78bead3c-webui-rc1-live-check-corrections.md (rational.requirements FR-01 to FR-07 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-78bead3c-webui-rc1-live-check-corrections.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push after each FR; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Files: only those in deliverable.files. No refactoring beside the functions named."
    - "Existing assertions and fixtures do not change. Name a conflict in report §5.0 and stop at that FR; go on with the others."
    - "No key or token in a test other than obvious dummies; no real base_url."
    - "Docstrings and comments name change-78bead3c and the FR id."
    - "Git (CLAUDE.md §4.0): record the starting commit; no merge into main, pull request, force-push or history rewrite."

specification:
  description: >
    FR-01 to FR-07 of change-78bead3c with the precisions below; then design,
    guide, mutations and report.
  requirements:
    functional:
      - "FR-01 rule: one function in chat/proposals.py takes the arguments of propose_document and the uuid of the session (entry uuid, None for a session without one) and returns the arguments to validate, or a problem text. It acts only for op create, a uuid that is None or empty, a session with a uuid U, and a kind whose DocumentSpec.generated holds coupled_docs. (a) U has no document of the kind, active or closed: uuid becomes U. (b) U has one, the kind is the evidence of a stage, and U has no document of an earlier stage in manifest order, so this kind started U: unchanged, a new work item (test_t4_only_a_new_session_is_linked in test_webui_documents_proposals.py shows this case with the issue). In the software-engineering model issue, change and prompt can each start a work item; a second change for an item with an issue is case (c). (c) otherwise the problem: 'uuid: this session belongs to work item U, which has a <kind> document (<path>); propose op group with uuid U to revise it'. The arguments given are not changed in place."
      - "FR-01 record: ToolSet gets the session's uuid at the time of the call through a callable, because the session can be linked while a reply runs. The stored proposal holds the uuid, so the cards show the work item. The result text of the tool names it: 'Proposal p-… for work item U recorded for the operator's decision.' only when the rule filled it in."
      - "FR-01 accept and edit: the rule is applied inside the validation under writer.LOCK as well, with the uuid the session has then, so a proposal stored without a uuid before the session was linked is written to the session's work item. Linking of a new session and of a register row (raw uuid None in a session without a uuid) stays as it is; an accept whose uuid was filled in links nothing."
      - "FR-02 runner: when the final message of a reply has no text (empty after strip) the message event is stored as now, followed by one error event. Texts: with discarded tool calls 'No answer: the planner asked for another tool call after the limit of <n> tool rounds. Send a message to continue.'; otherwise 'No answer: the model returned an empty reply.' The error event is not sent to the model."
      - "FR-02 context: to_openai gives an assistant event without tool calls whose content is empty after strip the content NO_REPLY. The stored event is not changed. An assistant event with tool calls keeps its empty content."
      - "FR-03: services/items.py gets finished(item): closed, or path set and current_stage None. The dict of an item keeps its keys. Used by tasks._apply_facts (the row is removed, also a paused one), runner._item_states (state 'closed', so the Settings screen shows complete) and runner._check_removable. Nothing else changes: the Show closed filter, the counts, the Pipeline and ready items keep their rules. The texts of the refusals stay."
      - "FR-04 _validate_audit_report_write: an entry of files with append is True (the boolean) for the tool create counts as keeping the content. append as another type, append at the top level, and other tools give the check as now. The refusal ends with: 'use the edit tool, or create with append true and a leading line break, or include the full existing content before your new entry.' Keep the beginning of the text."
      - "FR-05 services/items.py: audit_run(engine): the base name of task_file, else of task_ref, is audit-<text>-task.md, the name services/audits.py writes. approval_stages rule (ii) holds for an audit run only when the newest run of engine_control.runs(project_root) whose task names the item and that is no audit run (by its task name) has the outcome SHIPPED. The run history is read only in this case, once per items() call, and never for a loop run. The function keeps working for callers without a project root: then an audit run gives no stage. The field engine of an item stays."
      - "FR-05 engine routes: GET /api/engine/ gets accept_open: the item named by the run needs the approval of accept_stage. outcomeCard shows the SHIP card unless accept_open is false. BLOCKED of an audit run: no 'Return to stage'; the text of BLOCKED.md stays."
      - "FR-06 proposals.validate: 'summary: required, one line saying why; an argument of propose_document beside op, doc, uuid, fields and groups'."
      - "FR-06 tests screen: summary(run) gets a last line 'Started: <started>; ended: <ended>' with the values of the record. commandView replaces {targets} also inside a longer argument by the paths joined with blanks; an argument that is {targets} alone gives one argument per path, as now."
      - "FR-06 Access tab: a note under the readable paths: 'These paths limit the Logs screen and ad-hoc audits. The planner reads files with the MCP servers of ai/config.yaml, as a rule in the whole project folder.' The guide says the same in the section of the Access tab, with the hint that text the planner reads goes to its model provider."
      - "FR-07 force_stop: when the record's pid matches, append one line in the engine's log format whose message starts with 'engine stopped by request' and holds '(forced)' to the newest engine log of the state folder. Never follow a link, never create a file; a failure to write changes nothing else of force_stop. _summarise needs no change."
      - "FR-07 run history: the ten newest runs, below them a button 'Show all runs (<n>)' when there are more, which turns into 'Show the newest 10'. A selected older run is always shown. The state survives a redraw, not a new opening."
      - "FR-07 session list: .cses does not scroll; .sess takes the remaining height and scrolls; its buttons keep their height. Both layouts; also with a long title and with 60 sessions."
      - "Design: correct the sentences of design-7d400678 that state the former behaviour (find them by reading §7.1, §7.5, §7.6, §8.0 to §8.4 and the trace rendering paragraph), header and References name requirements v1.4, version 1.32."
      - "Guide guide-webui.md: Task register, Engine (run history), Settings (Access, Stored data), Chat sessions, Troubleshooting (a reply without an answer); next free version row."
    technical:
      language: "Python; JavaScript; CSS; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of the changed files", "Text is set with textContent only; no inline script or style (CSP)"]

design:
  architecture: "No new module. Three small functions (proposals: the session rule; items: finished, audit_run); the others are changes inside existing functions."
  components:
    - name: "session rule"
      type: "Function (ai/webui/src/chat/proposals.py)"
      purpose: "A create proposal of a linked session belongs to its work item (FR-01)"
      interface:
        inputs: [{ name: "project_root, manifest, args, session uuid", type: "as validate; str or None", description: "the arguments of propose_document" }]
        outputs: { type: "tuple", description: "the arguments to validate and a problem text or None" }
      logic: ["not a case of the rule: unchanged", "no document of the kind: fill in", "the kind that started this work item: unchanged", "else: problem"]
    - name: "finished"
      type: "Function (ai/webui/src/services/items.py)"
      purpose: "Accepted work items count as finished (FR-03)"
      interface:
        inputs: [{ name: "item", type: "dict", description: "an entry of items()" }]
        outputs: { type: "bool", description: "closed, or no stage left on its path" }
      logic: ["closed, or path and no current stage"]
    - name: "audit_run"
      type: "Function (ai/webui/src/services/items.py)"
      purpose: "Recognise the engine state of an audit run (FR-05)"
      interface:
        inputs: [{ name: "engine", type: "dict or None", description: "engine_control.engine_state" }]
        outputs: { type: "bool", description: "True for the task file of an ad-hoc audit" }
      logic: ["base name audit-<text>-task.md"]
  dependencies:
    internal: []
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-01): a linked session without uuid: change for an item with an issue only; result document; change for an item that has an issue and a change, active and closed; change for an item that a change started; issue for an item that has one; issue for an item without one; a design or audit document; another uuid given; a session without uuid; the Project session; a proposal recorded before the session was linked, accepted afterwards; an edited proposal. Through ToolSet, accept and edit.", expected: "as rules (a) to (c); the file lies under the session's UUID; reciprocal reference set; no second work item" }
    - { scenario: "R2 (FR-02): a stub provider that answers at the round limit with a tool call and no text, and one that answers with nothing; then a further message; a stored session with an empty reply from before", expected: "one message event, one error event with the text; the second request holds no assistant message without content and tool calls, alternates its roles, and gets its answer" }
    - { scenario: "R3 (FR-03): an accepted item with open documents, one with all documents closed, one in progress, one without a path; register rows Active, Deferred and without a UUID; Stored data, render one and all, archive, delete", expected: "rows of finished items removed, the others kept byte for byte; sessions of finished items can be rendered, archived and deleted; others refused with the present texts" }
    - { scenario: "R4 (FR-04): entries with append true, false, 'true', 1 and missing; two entries for the file, one with append; append at the top level; tools write and edit; an empty report; through run_loop with a stub model that appends twice", expected: "only the boolean true of create passes; the report holds both entries; one refusal text" }
    - { scenario: "R5 (FR-05): state SHIP of an audit run for an item whose latest loop run is SHIPPED, BLOCKED, stopped, and for one without a loop run; an audit of the project; a loop run after the audit; an accepted item; the engine screen with accept_open true, false and missing", expected: "acceptance only with SHIPPED; Review and accept as accept_open says; the run history is read only for an audit run" }
    - { scenario: "R6 (FR-06): the summary problem; the request text of Propose result document; the preview with {targets} alone, inside an ssh argument, and with no paths; the note of the Access tab", expected: "the texts of the specification" }
    - { scenario: "R7 (FR-07): force_stop with a log, with a linked log, without a log, with another pid; runs() afterwards, after a reset and with a later run; the history with 9, 10, 11 and 30 runs and a selected old run; the session list with 60 sessions in both layouts (headless browser)", expected: "outcome stopped; nothing written to a link or a new file; ten rows and the button; heading, buttons and search field stay visible while the list scrolls" }
  edge_cases:
    - "A session linked to a work item that no longer exists: rule (a) applies, as the UUID has no document."
    - "A finished item whose prompt is revised is in progress again; no row is created."
  validation:
    - "Baseline and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python, without other load; both checkers; record counts and skips."
    - "Mutations (not committed), each in its own copy: (V1) rule (a) left out in accept only; (V2) rule (b) for every kind that can start a work item; (V3) rule (c) fills in instead of refusing; (V4) no error event; (V5) to_openai unchanged; (V6) finished without the check of path; (V7) _apply_facts with closed; (V8) append compared by truth value; (V9) audit_run always False; (V10) the latest run of any type instead of the latest loop run; (V11) force_stop writes also when the pid differs; (V12) the selected older run hidden. Each fails its tests. Record results."
    - "Smoke in a headless browser with a fixture project: the Engine screen after an audit SHIP, the run history, the session list, Stored data of a finished item, a reply at the round limit. No console error."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-78bead3c-webui-rc1-live-check-corrections.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/webui/src/chat/proposals.py", content: "modified (FR-01, FR-06)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-01, FR-02, FR-03)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-02)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-03, FR-05)" }
    - { path: "ai/webui/src/services/tasks.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/plugins/engine/routes.py", content: "modified (FR-05)" }
    - { path: "ai/webui/src/plugins/engine/screen.js", content: "modified (FR-05, FR-07)" }
    - { path: "ai/webui/src/plugins/tests/screen.js", content: "modified (FR-06)" }
    - { path: "ai/webui/src/plugins/settings/screen.js", content: "modified (FR-06)" }
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified only if the test of the help texts asks for an entry of the new button" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-07)" }
    - { path: "ai/webui/doc/guide-webui.md", content: "modified" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-04)" }
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-07)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (version 1.32)" }
    - { path: "tests/webui/test_webui_rc1_live_check.py", content: "new (R1 to R3, R5 to R7)" }
    - { path: "tests/engine/test_audit_report_append.py", content: "new (R4)" }
    - { path: "tests/core/test_engine_control_forced_stop.py", content: "new (R7, force_stop and runs)" }
    - path: "dev/reports/report-78bead3c-webui-rc1-live-check-corrections.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final per Python version, R1
        to R7, V1 to V12, smoke); 4.0 Governance checks; 5.0 Deviations and
        judgement calls; 6.0 Observations; 7.0 Session branch, starting
        commit and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-07 met; R1 to R7 pass; V1 to V12 each fail their tests"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Last code change before the RC1 release gate. The operator runs the suite on macOS after the merge; another session audits this change."
```

Copyright (c) 2026 William Watson. MIT License.
