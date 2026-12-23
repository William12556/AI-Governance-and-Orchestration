Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-ee853b77"
  task_type: "code_generation"
  source_ref: "change-ee853b77"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-ee853b77"
    change_iteration: 1

context:
  purpose: >
    Correct the three security-relevant findings, the test gap and
    observation O-01 of audit-9dac8a16, so that the findings part of the RC1
    release gate can be met, and let the manifest explain the keywords of
    the task register.
  integration: >
    Start only after change-3a3db5d6 is merged into main. Base: origin/main;
    run git fetch origin and git merge --no-edit origin/main first. No other
    session changes code. Read first: CLAUDE.md; dev/README.md §7.0, §7.1;
    dev/audit/audit-9dac8a16-verification-2026-12-22.md §5.0, §8.0, §9.0,
    §11.1; dev/reports/report-3a3db5d6-webui-rc1-completion.md §1.0; design-7d400678
    v1.31 §10.3; the files in deliverable.files; their tests.
  knowledge_references:
    - "dev/change/change-ee853b77-webui-rc1-gate-findings.md (rational.requirements FR-01 to FR-06 are normative)"
    - "dev/issue/issue-ee853b77-webui-rc1-gate-findings.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation. Run the full suite with python3.11 and with the newest Python at hand."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, dev/audit/, governance.md, the recipes or the checkers."
    - "Existing tests: no existing assertion changes. A conflict: leave that point out, record it in report §5.0 and go on."
    - "The texts of FR-01 to FR-06 in the change are the measure, not only the places named here. Search for other reads of the state folder and other messages with an address, and treat them alike when they are in the files of deliverable.files; name any other in report §6.0."
    - "No key or token in a test other than obvious dummies; no real base_url."
    - "Docstrings and comments name change-ee853b77 and the FR id."
    - "Git (CLAUDE.md §4.0): stay on this session's branch, or a new one if the old one was deleted; record the starting commit; commit and push after each FR; no merge into main, pull request, force-push or history rewrite."
    - "Baseline: the full suite with both Python versions before the first edit."

specification:
  description: >
    FR-01 to FR-06 of change-ee853b77 with the precisions below, in the order
    FR-02, FR-03, FR-01, FR-05, FR-04, FR-06, guide; then mutations, smoke and report.
  requirements:
    functional:
      - "FR-02: the messages of both await_ready methods in providers.py that hold self.base_url show _log_url(self.base_url) instead. In the exception text that these messages append, each occurrence of base_url, with and without a trailing '/', is replaced by the same text, after self.redact. The orchestrator needs no change; its log line, BLOCKED.md and the console take the text from the exception."
      - "FR-03 headings, audits.engine_findings. Condition: a line that starts with '#', has text after its '#' characters, is no block heading (HEADING), is not the text 'Findings' in any letter case, and has below it, up to the next '#' line, no non-empty line other than '---', and that next '#' line, if any, does not have more '#' characters. Such a heading is one finding in file order: severity unknown, location the heading's text, text UNREADABLE. When a report has only such headings, that is no other finding and no block with a plain '- No findings' line, the result stays the one NO_ENTRY finding as now."
      - "FR-03 repeated keys: docs.repeated_keys(text) in ai/core/src/docs.py returns the repeated mapping keys of the first yaml block as a list of (key, line in the block), at any depth, in document order. It uses yaml.compose with the safe loader, compares scalar keys by tag and value, visits each node once (an alias can name its own collection), and returns [] for a text without a readable block; it never raises. parse and first_yaml_block stay as they are. A T08 report view gets one finding per repeated key after the record's other findings: severity unknown, location NO_LOCATION, text \"The record repeats the key '<key>' (line <n> of its yaml block); only the last value is read. See the document.\" The key is written on one line with at most 80 characters. _with_ids numbers these findings with the others, so that they can get dispositions and Close waits for them."
      - "FR-01 single files, engine_control: _valid_record and read_launch_record read through _read_plain. A linked run.json counts as a record that is present and not valid, as an unreadable one does now; a linked mcp-run.json counts as absent."
      - "FR-01 launch record: start() writes mcp-run.json with atomic.write_atomic, which replaces a link instead of following it; otherwise the pid of a run would be written to the target and not be found again. engine-mcp's _read_run_record returns engine_control.read_launch_record(state_dir)."
      - "FR-01 linked state folder: engine_state and read_launch_record get the optional argument project_root=None. When it is given and plainfiles.plain_folder(project_root, state_dir) answers LINKED, engine_state determines status, iteration and rc as now, but blocked_detail and stopped_detail are NOT_READ where they would have text, and task_file and task_ref are None; read_launch_record returns {}. A state folder outside the project that is no link stays as now (the operator configures it). live_run, start, stop, reset and the refusals keep working on the pid and the status, without the argument. Every caller in ai/webui/src/ that shows or passes on a text or a task name gives project_root: services/status.py (both calls), services/items.py, plugins/engine/routes.py, chat/runner.py and chat/reviews.py; a caller that uses only status and rc may leave it out. engine-mcp gives it for the record of engine_status."
      - "FR-01 Engine route: 'record' in GET /api/engine/ holds only the fields that engine_control.start() writes, one constant in engine_control.py used by both; 'overrides' only the keys worker and reviewer with text values."
      - "FR-01 evidence: context._evidence reads work-summary.txt and awaiting-approval.md through plainfiles.open_below when the state folder lies in the project, else through open_plain. For a link, a linked folder or no regular file the text is NOT_READ. reviews._file_hash follows the same rule with a fixed hash value for such a file, so that a file that is replaced by a link counts as changed."
      - "FR-05: main_async calls _archive_audit_artifacts only when rc is 0 and the recipe set of the run is 'audit'. The function itself stays as it is; its docstring says who calls it."
      - "FR-04: a test for tool arguments in which a configured key is the name of a JSON key, at the top level and nested; the code in services/trace.py does not change."
      - "FR-06: manifest.yaml of the software-engineering model gets the keys Active, Planned, 'Open — not raised', Deferred and Parked in help.statuses, with the texts that help-catalogue.yaml has now under register.status-*. These five entries leave help-catalogue.yaml. plugins/tasks/screen.js gives the status chip the tip id status.<row status>, without a table of its own; a status that the manifest does not explain has no tip. The loader ai/core/src/manifest.py does not change (known_statuses accepts these keys); model.version stays 12.19, because governance.md does not change."
      - "Guide guide-webui.md: §10.0 one sentence each for a heading without text and for a repeated key; §17.0 the row about links names the state folder's records and the planner's evidence. Next free version row."
    technical:
      language: "Python; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src/ and ai/webui/src/", "README.md document layout; GFM heading slugs"]

design:
  architecture: "One rule each for links (plainfiles), for addresses (_log_url) and for findings (nothing is left out without notice); this change applies them where they were missing."
  components:
    - name: "repeated_keys"
      type: "Function (ai/core/src/docs.py)"
      purpose: "Find mapping keys that yaml.safe_load drops (FR-03)"
      interface:
        inputs: [{ name: "text", type: "str", description: "a governance document" }]
        outputs: { type: "list of (str, int)", description: "key and its line in the yaml block" }
      logic: ["yaml.compose", "each node once", "never raises"]
    - name: "engine_state"
      type: "Function (ai/core/src/engine_control.py)"
      purpose: "Status without texts of a linked state folder (FR-01)"
      interface:
        inputs: [{ name: "project_root", type: "path or None", description: "enables the check of the folder" }]
        outputs: { type: "dict", description: "as now" }
      logic: ["the status is always determined", "texts and task names only from an admitted folder"]
  dependencies:
    internal: ["ai/core/src/plainfiles.py, atomic.py"]
    external: []

testing:
  unit_tests:
    - { scenario: "H1 (FR-02): both provider classes with the base_url forms of R10 that have a credential; a server that does not list the model, a refused connection, a timeout, an exception whose text holds the base_url with and without '/'; the orchestrator with such a provider", expected: "no KEY in the exception, the echo lines, the log, BLOCKED.md, the console output or GET /api/engine/; host and port still shown" }
    - { scenario: "H2 (FR-03): after a '- No findings.' block, '### High: SQL injection in src/b.py login()'; lines '#1 High: a' and '#2 High: b'; a last heading after a finding with fields; a title followed by blocks; '## Findings' and '## FINDINGS' before blocks; '## Group' followed by '### Item' with and without text; a heading followed by '---' and prose; '#' alone; a report with headings only", expected: "listed; both listed; listed after it; not listed; not listed; 'Item' or its text only; the prose only; not listed; one NO_ENTRY" }
    - { scenario: "H3 (FR-03): T08 with 'high' twice, 'findings' twice, 'description' twice in one entry, a quoted and a plain spelling of one key, the same key in two different mappings, an alias to its own list, a key of 300 characters; Close before and after a disposition for the additional entry", expected: "one entry per repetition with key and line; the last two forms give none for the different mappings and end for the alias; 409, then closed" }
    - { scenario: "H4 (FR-01): run.json, mcp-run.json, BLOCKED.md, STOPPED.md, work-summary.txt and awaiting-approval.md, each as a link to a file outside with a marker text; GET /api/engine/, GET /api/dashboard/, GET /api/items/, engine-mcp engine_status, the planner's request, a review", expected: "the marker nowhere; the screens answer 200" }
    - { scenario: "H5 (FR-01): the state folder, and ai/ itself, as a link to a folder outside with all these files, for a live, a blocked, a stopped and a shipped run", expected: "the marker nowhere; status, iteration and rc right; Start, a test run and a role change refused during the live run" }
    - { scenario: "H6 (FR-01): start() with mcp-run.json as a link; a project root reached through a link; a state folder outside the project given by loop.state_dir", expected: "the target unchanged, a regular record, live_run finds the pid; texts shown as now in both other cases" }
    - { scenario: "H7 (FR-05): a loop run that ships with ai/state/audit-report.md present; an audit run", expected: "nothing new in ai/workspace/audit/; archived as before" }
    - { scenario: "H8 (FR-04): a rendered session with tool arguments whose key names hold a configured key, plain and nested", expected: "no key in the file" }
    - { scenario: "H9 (FR-06): each status of task_register in the installed manifest; the Task register screen with a manifest whose texts and statuses are different; an unknown status", expected: "a text in help.statuses and none in the catalogue; the chips show the texts of that manifest (V-09); no tip" }
  edge_cases:
    - "A run that starts, stops or ends while the status is read: no additional error (_read_plain opens a replaced file again)."
    - "All T08 records in dev/audit/ and dev/audit/closed/: list the repeated keys found, if any, in report §6.0; do not change these documents."
  validation:
    - "Baseline before any edit and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python; both checkers; record counts and skips."
    - "After: no failures with either version; H1 to H9 pass; both checkers 0 errors on dev/."
    - "Mutations (not committed), each in its own copy, against the test files concerned: (Z1) base_url shown in one of the messages, each in turn: H1 fails. (Z2) the exception text not cleaned: H1 fails. (Z3) headings without text not listed: H2 fails. (Z4) the comparison of heading levels removed: H2 fails. (Z5) repeated keys looked for at the top level only: H3 fails. (Z6) the entries for repeated keys left out of the view: H3 fails. (Z7) read_launch_record with read_text: H4 fails. (Z8) _valid_record with read_text: H4 fails. (Z9) _evidence with read_text: H4 fails. (Z10) project_root not passed, for each caller whose answer holds a text or a task name in turn: H5 fails. (Z11) status unknown for a linked folder: H5 fails. (Z12) start() with write_text: H6 fails. (Z13) the recipe set not asked: H7 fails. (Z14) audit mutation V9: H8 fails. (Z15) the text of one keyword removed from the manifest: H9 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator): (H-S1) Engine with a linked state folder: status shown, no text of the target; (H-S2) Audits: a report with a finding on a heading line is listed, disposed of and closed; no console error on any screen. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-ee853b77-webui-rc1-gate-findings.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/core/src/engine_control.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-02)" }
    - { path: "ai/core/src/docs.py", content: "modified (FR-03, repeated_keys)" }
    - { path: "ai/core/README.md", content: "modified only if it lists functions; version row" }
    - { path: "ai/engine/mcp/server.py", content: "modified (FR-01)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-05)" }
    - { path: "ai/webui/src/services/audits.py, status.py, items.py", content: "modified (FR-01, FR-03)" }
    - { path: "ai/webui/src/plugins/engine/routes.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/context.py, reviews.py, runner.py", content: "modified (FR-01)" }
    - { path: "ai/governance/software-engineering/manifest.yaml", content: "modified (FR-06, help.statuses only)" }
    - { path: "ai/webui/src/help-catalogue.yaml, ai/webui/src/plugins/tasks/screen.js", content: "modified (FR-06)" }
    - { path: "ai/webui/doc/guide-webui.md", content: "modified (§10.0, §17.0, version row)" }
    - { path: "tests/webui/test_webui_rc1_gate.py, tests/engine/test_rc1_gate_engine.py", content: "new (H1 to H9)" }
    - path: "dev/reports/report-ee853b77-webui-rc1-gate-findings.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with the
        state of FR-01 to FR-06; 2.0 Files changed; 3.0 Test results
        (baseline and final per Python version, H1 to H9, Z1 to Z15, smoke
        H-S1 and H-S2); 4.0 Governance checks; 5.0 Deviations and judgement
        calls; 6.0 Observations; 7.0 Session branch, starting commit and all
        commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-06 met; H1 to H9 pass; Z1 to Z15 each fail their tests; smoke H-S1 and H-S2 pass"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Last code change before the combined RC1 live check. The operator runs the suite on macOS after the merge."
```

Copyright (c) 2026 William Watson. MIT License.
