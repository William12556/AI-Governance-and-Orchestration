Created: 2026 December 7

```yaml
prompt_info:
  id: "prompt-22173e83"
  task_type: "code_generation"
  source_ref: "change-22173e83"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-07"
  iteration: 1
  coupled_docs:
    change_ref: "change-22173e83"
    change_iteration: 1

context:
  purpose: >
    Let the planner propose governance documents and let the operator
    accept or reject them in the chat: a propose_document tool, proposal
    and decision events, a proposal card, and a document writer that builds
    or revises a document from its template, runs the linter and undoes the
    write on an ERROR. Web GUI work item 2c1.
  integration: >
    State: main at or after dcc5b9f (2b2b merged with its audit). Read
    before editing: ai/core/src/manifest.py (DocumentSpec: kind, template,
    root, folder, prefix, generated, fields, groups, approval_from,
    approval_to; _template_block), ai/core/src/docs.py, ai/core/src/atomic.py
    (write_atomic), ai/core/src/stages.py (scan, work items, blob hashes),
    ai/webui/src/services/documents.py (list_documents, _pattern
    '<prefix>-<uuid>-<slug>.md', view, GENERATED_GROUPS), services/items.py,
    ai/webui/src/chat/ (tools.py ToolSet, GUI_TOOL_NAMES, dispatch,
    _schema; runner.py ChatService start, _begin, _run, view, open_item,
    regenerate; sessions.py append, update, visible, SETTING_KEYS,
    _entry_from_events; context.py build, to_openai, context_block),
    server.py (_add_chat_routes, guarded, security middleware),
    static/chat.js (renderEvents, actionRow, act), static/app.css.
    The manifest's documents: block and the templates in
    ai/governance/software-engineering/templates/ (T03 to T08 with their
    'Template' and 'Schema' sections). ai/engine/src/linter.py: CLI
    'linter.py <workspace>'; prints 'SEVERITY [check] path: message' per
    finding (Finding.__str__) and exits 1 on an ERROR; its _ENUMS and
    _COUPLING tables are the checks the written documents must pass. Run it
    as a subprocess, as the GUI runs approve.py; never import ai/engine/.
    Tests: tests/webui/fixture_project.py, chat_support.py,
    test_webui_chat_*.py, test_webui_screens.py. Every existing assertion
    must keep passing unchanged, except the three exact tool-set assertions
    named in constraints; check the existing tests of each function before
    changing it.
  knowledge_references:
    - "dev/change/change-22173e83-webui-document-proposals.md"
    - "dev/issue/issue-22173e83-webui-document-proposals.md"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-04, FR-05-01, CON-08, CON-09, NFR-02, NFR-05"
    - "dev/design/design-7d400678-web-gui.md §5.2, §7.2, §7.3, §8.3, §8.4, §9.1, §10.1"
    - "ai/governance/software-engineering/governance.md P00.10 (document naming), P00.14 (closed documents)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine, approve.py, the checkers, governance documents, the manifest, the templates, planner-profile.yaml, the plugins' screens, Overwatch, READMEs, dev/design/, dev/requirements/ or dev/task.md."
    - "Existing tests (amendment 1): propose_document is added to tools.GUI_TOOL_NAMES. These three assertions fix the exact offered tool set and may be changed only by adding propose_document to the expected names, in the position the implementation gives it: tests/webui/test_webui_chat_settings.py test_t8_tool_list (the list at about :616-617, with source gui); tests/webui/test_webui_chat_routes.py the sorted names sent to the provider (about :141); tests/webui/test_webui_chat_services.py test_t8_offered_tools_and_call_time_refusal (sorted(ts.names), about :289). No other existing assertion changes; name each changed line in report §2.0."
    - "CON-08: nothing approves; approvals.yaml is never written. CON-09: propose_document writes only a session event; every project file write happens in the accept route, on the operator's request. No other tool is added."
    - "P00.14: a closed document (any path containing a closed/ folder) is never revised; a proposal for one is invalid."
    - "NFR-05: session files append-only; every project file write through write_atomic; an undo restores the previous bytes through write_atomic or removes a file the accept created."
    - "NFR-02 unchanged: no key value in any response, event, file or log."
    - "Blocking work (file writes, the linter subprocess, stage scans) off the event loop (asyncio.to_thread), as change-6f872f37 established."
    - "Front end: no inline style attribute, no inline script, no external library."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Nine requirements with the tests under testing.unit_tests. Docstrings and comments of new or changed code name change-22173e83."
  requirements:
    functional:
      - "FR-01 (propose_document tool) tools.py offers the GUI tool propose_document with arguments op ('create' | 'group'), doc (a kind of the manifest's documents: block), uuid (8 hex, or null for the first document of a new work item; required for group), fields (object, for create: the root fields of DocumentSpec.fields that the planner supplies), groups (object: for create, any of DocumentSpec.groups; for group, exactly one group, where the name 'fields' stands for the root fields) and summary (one line, why). The description states that the tool records a proposal for the operator and writes nothing. The tool result is 'Proposal p-<8 hex> recorded for the operator's decision.' or 'Error: <reason>' for an invalid proposal; the error lists every problem found."
      - "FR-02 (validation) chat/proposals.py validates a proposal against the manifest and the template: doc a known kind; op create with uuid null or a uuid that has no document of this kind yet, op group with an existing document of this kind and uuid that is not under a closed/ folder; no generated key (DocumentSpec.generated, version_history, metadata) supplied; only known field and group names, and only known keys inside a group (the template's keys of that group); for create, every required key of the template Schema's root and required groups present after merging the template's defaults; every enum value of the Schema respected. Amendment 1: a key counts as present only when its merged value is not empty; empty means null, an empty string, an empty list or mapping, or a list or mapping whose values are all empty (template placeholders). Enum rules (the Schema's enum and the linter's _ENUMS for the kind) are checked on the merged values, so an enum field left at the template's empty default is an error unless the enum allows the empty string. The template Schema section is the second fenced yaml block, after the '## Schema' heading; read required and enum directly (no JSON Schema library); conditional schema rules (allOf/if-then) are applied for the cases named in FR-04. The linter remains the authoritative check at accept time."
      - "FR-03 (proposal and decision events) A valid proposal is appended to the session as {type: proposal, id: e-<8 hex>, proposal: {id: p-<8 hex>, kind: document, op, uuid, doc, fields, groups, summary, state: pending}, time} (design §8.4). A decision is appended as {type: decision, id, proposal: <p-id>, state: accepted | rejected | superseded, reason, path, warnings, time}. A new pending proposal for the same uuid, doc and (for group) group supersedes earlier pending ones (decision events with state superseded). The view gives each proposal event its current state. Proposal and decision events are not counted as messages and are not sent to the model except as follows: context.build sends a proposal as the tool result already stored and a decision as one short system line ('Proposal p-.. accepted: <path>' or 'rejected: <reason>')."
      - "FR-04 (document writer) New services/writer.py. create: choose the path ai/workspace/<folder>/<prefix>-<uuid>-<slug>.md, slug from the title (lowercase, a-z0-9 and hyphens, at most 40 characters, else the kind); content: the line 'Created: <YYYY Month D>' (as the dev/ documents), a blank line, one fenced yaml block, a blank line and the footer. Amendment 1: the footer is the last line of the template file that starts with 'Copyright' (every template T03 to T08 ends with one). The yaml block holds the template's YAML (root and groups, in template order) with the template's defaults, the proposal's fields and groups merged in, and the generated fields filled: id '<prefix>-<uuid>', date YYYY-MM-DD, iteration 1, coupled_docs '<kind>_ref' keys set to '<kind>-<uuid>' when a document of that kind exists for the uuid (with its iteration in the matching '_iteration' key), version_history [{version: '1.0', date, changes: ['Initial <kind> (proposal <p-id>)']}] and metadata from the template with schema_type the kind. Amendment 1: version_history and metadata are written only when the template's YAML has them (T03 prompt has neither); for a prompt whose source_ref starts with 'design-', coupled_docs is omitted (T03 Schema allOf/if-then), otherwise its change_ref and change_iteration come from the work item's change document. group: replace that group (or the root fields) of the existing document's yaml block, keep every other byte outside the yaml block, and append a version_history entry (minor version + 1, changes ['Revised <group> (proposal <p-id>)']) when the document has version_history. Write with write_atomic. Dump YAML with yaml.safe_dump(sort_keys=False, allow_unicode=True, width=1000)."
      - "FR-05 (reciprocal references, amendment 1) The templates declare these reciprocal keys, which the writer sets in the other document in the same accept, unless that document is closed: when a change is created for a uuid with an issue, the issue's issue_info.coupled_docs.change_ref ('change-<uuid>') and change_iteration (the change's iteration); when a result is created for a uuid with a test, the test's test_info.coupled_docs.result_ref ('result-<uuid>'). The linter's _COUPLING checks only the outgoing references (change to issue, prompt to change, test to prompt, result to test), which FR-04 fills."
      - "FR-06 (linter and undo) After the writes, run '<sys.executable> ai/engine/src/linter.py ai/workspace' from the project root, in a thread, timeout 120 s. Findings on the written files: an ERROR undoes every write of this accept (previous bytes restored, created files removed) and the accept answers 422 {error: 'Linter: <first error line>', findings: [...]} with the proposal still pending; WARN findings are returned as warnings and recorded in the decision event. Findings on other files are ignored. A linter that cannot run answers 500 and undoes."
      - "FR-07 (status reset, FR-04-05) When a group revision changes a document whose DocumentSpec has approval_to and whose status field (the stage's status_field, else <root>.status) equals approval_to, the writer sets it to approval_from in the same write and the response says so. The stage report's blob check marks the stage approval stale by itself; approvals.yaml is not touched."
      - "FR-08 (routes and new work items) POST /api/proposals/{id}/accept {session} and POST /api/proposals/{id}/reject {session, reason} (design §5.2): 404 unknown proposal in that session, 409 not pending or while a reply of the session runs, 400 missing reason. Accept validates again (FR-02, the workspace may have changed), writes (FR-04 to FR-07) and appends the decision. For uuid null, the writer chooses an unused 8-hex UUID (no file name in ai/workspace/ or its closed/ folders contains it), and the session is linked: a settings event {uuid} and the index entry's uuid; ChatService.open_item(uuid) returns a session linked to that uuid before it creates item-<uuid>; the context block and status line treat a linked session as the work item's session. Reject appends the decision and then starts a reply as POST .../messages does, with the operator message 'Proposal <p-id> rejected: <reason>'; responds 202 {reply}."
      - "FR-09 (proposal card) chat.js renders a proposal event as a card: doc kind, op, uuid (or 'new work item'), the summary, the proposed fields and groups as a collapsible YAML-like list, and its state. A pending card has Accept and Reject; Reject asks for a reason in an inline input. Accept shows the written path, warnings and a status reset notice; a 422 shows the linter's first error and keeps the card pending. Decided cards show their state and reason. The cards follow the 2b2b rule: no action while a reply runs."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "chat/proposals.py (validation, events), services/writer.py (files, linter, undo), routes in server.py, card in chat.js."
  components:
    - name: "writer"
      type: "module"
      purpose: "Build or revise a document from its template, run the linter, undo on ERROR"
      interface:
        inputs: [{ name: "project_root, manifest, proposal", type: "path, Manifest, dict", description: "validated proposal" }]
        outputs: { type: "dict", description: "{path, written, warnings, status_reset}" }
        raises: ["WriteError(status, message, findings)"]
      logic: ["plan writes; write_atomic each; lint; undo all on ERROR"]
  dependencies:
    internal: ["manifest", "atomic", "stages", "services.documents", "chat.sessions", "chat.tools"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01, FR-02): valid create and group proposals; each invalid case (unknown kind, unknown field, unknown group key, generated key, missing required, required key left at an empty template default, enum violation, enum field left empty, group on a missing or closed document, create of an existing kind)", expected: "proposal event for the valid ones; tool error listing the problems for each invalid one; no file written" }
    - { scenario: "T2 (FR-01): ToolSet offer", expected: "propose_document offered with the GUI tools and in GUI_TOOL_NAMES; the read-only MCP filter unchanged" }
    - { scenario: "T3 (FR-03): two pending proposals for the same doc and group", expected: "the first superseded; states in the view; not counted as messages" }
    - { scenario: "T4 (FR-04): accept a create for each kind of the manifest in a fixture workspace, including a prompt with a change source and one with a design source", expected: "file at the P00.10 path; generated fields filled; template order; footer from the template; no version_history or metadata for the prompt; coupled_docs omitted for the design source; linter without ERROR on it" }
    - { scenario: "T5 (FR-04): accept a group revision", expected: "only that group and version_history changed; bytes outside the yaml block unchanged" }
    - { scenario: "T6 (FR-05): accept a change for a work item with an issue; a result for a work item with a test; a change whose issue is closed", expected: "issue change_ref and change_iteration set in the same accept; test result_ref set; the closed issue untouched" }
    - { scenario: "T7 (FR-06): a proposal whose written file the linter rejects (fixture forcing an ERROR); an ERROR in an unrelated file; a WARN on the written file", expected: "422 and every write undone, proposal pending; accepted; accepted with the warning recorded" }
    - { scenario: "T8 (FR-07): group revision of a change with status approved", expected: "status proposed in the written file; response notes the reset; approvals.yaml unchanged" }
    - { scenario: "T9 (FR-08): accept with uuid null", expected: "unused UUID chosen; settings event and index uuid; open_item(uuid) returns this session; context block names the work item" }
    - { scenario: "T10 (FR-08): reject with a reason; without a reason; accept or reject twice; while running; without token", expected: "decision event and a reply started with the rejection message; 400; 409; 409; 403" }
    - { scenario: "T11 (FR-03): build() after a proposal and a decision", expected: "tool result kept with its call; the decision as one system line" }
    - { scenario: "T12 (FR-09): static checks of chat.js and app.css", expected: "card, Accept, Reject with reason, no inline style or script" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T12 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), fixture project with a stub provider that calls propose_document, 1440x900, light and dark: a create card for a new work item, accept, the file and the linked session; a group revision of an approved change, accept, status reset notice; a rejected proposal with a reason and the reply that follows; a forced linter ERROR shown on the card; no console message. Record each step in the report."
    - "Mutation checks (not committed), full offline suite, each in its own worktree: (M1) enum values not checked: T1 fails. (M2) generated keys accepted: T1 fails. (M3) no supersede: T3 fails. (M4) group revision rewrites the whole file: T5 fails. (M5) no undo on ERROR: T7 fails. (M6) ERRORs on other files block: T7 fails. (M7) no status reset: T8 fails. (M8) a used UUID can be chosen: T9 fails. (M9) reject starts no reply: T10 fails. (M10, amendment 1) empty template defaults count as present: T1 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-22173e83-webui-document-proposals.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: feat(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/proposals.py", content: "new (FR-01 to FR-03)" }
    - { path: "ai/webui/src/services/writer.py", content: "new (FR-04 to FR-07)" }
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-03, FR-08)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-03, FR-08)" }
    - { path: "ai/webui/src/chat/context.py", content: "modified (FR-03, FR-08)" }
    - { path: "ai/webui/src/server.py", content: "modified (FR-08)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-09)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-09)" }
    - { path: "tests/webui/", content: "added cases, helpers and fixtures; existing assertions unchanged except the three named in constraints" }
    - path: "dev/reports/report-22173e83-webui-document-proposals.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed (with the three changed tool-set assertions); 3.0 Test
        results (baseline and final counts, T1 to T12, browser smoke steps,
        M1 to M10); 4.0 Governance checks (including the reciprocal keys of
        FR-05 and the written document layout); 5.0 Deviations (or 'None');
        6.0 Observations, including what the operator should check live in
        GTach; 7.0 Session branch, starting commit and all commit hashes.
        Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-09 met; T1 to T12 pass; M1 to M10 each fail their test"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except the three named in constraints; both checkers 0 errors on dev/"
  - "No project file written outside the accept route; approvals.yaml never written"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch, starting commit and all hashes"

notes: "Work item 2c1 of the web GUI. Amendment 1 (2026-12-07), after the first implementing session stopped on the tool-set assertions (stop report on branch claude/great-fermat-n1y8c3, not merged): permission to extend three exact tool-set assertions; 'present' and enum rules on merged values; footer, version_history and metadata per template; prompt coupled_docs for a design source; reciprocal keys named. The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in GTach before closure. Work item 2c2 (Documents screen and the 2c fix points) follows."
```

Copyright (c) 2026 William Watson. MIT License.
