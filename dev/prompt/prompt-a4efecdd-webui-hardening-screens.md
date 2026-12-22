Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-a4efecdd"
  task_type: "code_generation"
  source_ref: "change-a4efecdd"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-a4efecdd"
    change_iteration: 1

context:
  purpose: >
    RC1 hardening part 2: the deferred findings of batches A, B1, C1 and C2
    in the screens, guides, documents and the propagation script.
  integration: >
    Base: the current head of this session's branch, after change-a0ffeb1d.
    No other session changes code. Read first: CLAUDE.md; dev/README.md §7.1;
    the findings sections of the audits named in issue-a4efecdd (the
    remediation text of each finding applies unless a precision below says
    otherwise); dev/mockups/webui-prototype.html vTests; the files in
    deliverable.files; their tests; the reports of the previous prompts of
    this queue (6a18c2a1, 3da86f31, a0ffeb1d) for what changed in the same
    files.
  knowledge_references:
    - "dev/change/change-a4efecdd-webui-hardening-screens.md (rational.requirements FR-01 to FR-08 are normative)"
    - "dev/issue/issue-a4efecdd-webui-hardening-screens.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, the checkers or the services other than items.py and settings.py."
    - "Existing tests: no existing assertion changes, except that the name check of tests/engine/test_overwatch_removed.py is limited to the text outside version histories (FR-07); that the last loop of test_h8_web_gui_guide_sections_and_examples in test_webui_help.py asserts instead that the three sections hold none of 'as designed', 'until then' and 'batch B' (FR-07); and that the cases of test_webui_settings.py for an unchanged role, planner or framework path follow FR-09. Any other conflict: leave that finding out, record it in report §5.0 and go on."
    - "A finding that turns out to be fixed already: say so in report §5.0 with the evidence; add the test if it is missing."
    - "governance.md and the primers: only the restored history rows change; no new version row, no version number change."
    - "Front end: no inline style, inline script or innerHTML; text through textContent."
    - "Docstrings and comments name change-a4efecdd and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): stay on this session's branch; record the starting commit of this prompt; commit and push after each FR; the only merge is that of origin/main for the extension of 2026-12-22 (FR-09); no pull request, force-push or history rewrite."
    - "Baseline: the full suite before the first edit."

specification:
  description: >
    FR-01 to FR-09 of change-a4efecdd with the precisions below, in the order
    FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-08, FR-09, FR-07; then mutations,
    smoke and report.
  requirements:
    functional:
      - "FR-01 the drawer covers the message area only: its lower edge ends at the composer's upper edge, also when the composer grows, in Over/under and Side by side, and with the chat region at its smallest size; the drawer scrolls inside. The sessions list and every other panel over the chat are checked by the same rule. The composer keeps its width. No JavaScript measuring if the layout can do it."
      - "FR-02 Engine screen: params.run selects that run in the history as a click does, shows its gates and log and scrolls its row into view. Tests screen: params.uuid with params.run selects the item and shows the run. Audits screen: params.report selects the report of that path. A run or report that is not listed gives one line, for example 'Run <id> is no longer available', and the default view. A parameter applies to that opening only, not to later redraws. In the work item details an audit report that the Audits screen lists opens there; the guide's sentence changes with it."
      - "FR-03 data-tip on every chip that shows a stage (stage.<id>), a document status (status.<value>), and an engine or test state; missing texts for engine and test states come into help-catalogue.yaml under controls. A chip without a known text has no title. Applies to Dashboard, Work items, Documents, Engine, Tests, Audits and Task register."
      - "FR-04 Tests: the test-plan card of vTests with the T04 path, type, status and Open (opens Documents at the path), or the present 'Write test plan with planner' when there is none. Output events are kept from the moment Run tests is pressed and matched to the run id of the answer. Tests keeps the last 5000 lines, Logs the last 10000; above that the first line reads '<n> earlier lines not shown'; the Logs filter works on the kept lines and says so. A redraw of the Logs view adds the new lines and does not rebuild the whole list."
      - "FR-05 chat.js: a sequence number per work item in loadTestLines, as state.listSeq does; openExisting rejects with the server's text for an id that is neither listed nor loadable, with and without send, and the chat region shows the same text; the callers show the error where they show others. Cards: the head names the kind ('Task register entry', 'Audit dispositions', 'Audit index') and the target (row text, report, audit target) instead of 'new work item' and 'Proposal: create <kind>'. The audit-index card also names the auditor model in its head, or 'default (reviewer model)' (report-6a18c2a1 §6.0 item 6)."
      - "FR-06 items.py: a UUID counts when it stands between characters that are not hexadecimal digits or at the ends of the name, in run task paths, run ids where they are used, and audit file names; one function for all."
      - "FR-08 propagate.sh: the list of framework blobs includes those introduced by merge commits (git log with --diff-merges=separate, or -m where the git version lacks it). Time and output for the other cases stay. A test builds a small repository whose merge resolution created the version."
      - "FR-07 history rows: restore the version-history rows named in audit-9d647a8e F-03 from the text before change-9d647a8e (git show of the parent of its first commit), word for word; list each file and row in report §2.0. The rows that change-9d647a8e added stay."
      - "FR-07 guides: guide-webui.md §5.0, §7.0 and §10.0 describe the delivered screens without 'as designed' and 'until then'; §10.0 names that Close audit also moves the index, that only dispositions recorded by the GUI count, and that an audit run writes in the engine state only; §8.0 names the note on a left-over audit index; §12.0 the diff of a commit; §9.0 the node id as target; §17.0 a row for a readable path that is a link. Check every section against the screens after the queue's changes. A version row. guide-engine-operations: §2.3 says which files Reset removes, as _RESET_FILES has them; a version row."
      - "FR-07 others: ai/core/README.md §1.0 names every module of ai/core/src/ in half a sentence, engine_control.py with start, stop, runs and liveness; a version row. .gitignore: remove overwatch.html and ai/dashboard-alerts.md. docs/guide-install.md: a downstream project that used Overwatch deletes overwatch.html and the two .gitignore entries by hand; a version row. ai/webui/src/plugins/README.md: check rows and routes of all eleven plugins against the code."
      - "FR-09 settings.validate (planner review of change-3da86f31; report-3da86f31 §6.0 items 1 and 2): a role, the planner and framework_path are errors only when the draft changes them. An unchanged one with a problem (provider not configured, not usable, of kind anthropic, without a readable key or not answering; model not offered; no planner set; clone not found) does not stop the save. Such a problem is returned as a note {field, message} in the list notes of the 200 answer of POST /api/settings/ (an unset planner gives no note), and the screen shows the notes after the save under 'Saved. Please check:', until the next edit or load. Every other rule of FR-13-04 stays an error for unchanged values too. A changed role, planner or path is checked as now. guide-webui.md §13.0 says so in one sentence."
    technical:
      language: "JavaScript (ES modules); CSS; Python; Bash; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/", "README.md document layout; GFM heading slugs"]

design:
  architecture: "Small corrections in the existing screens; navigation parameters follow the pattern of the Work items and Help screens."
  components:
    - name: "chat region layout"
      type: "CSS and chat.js"
      purpose: "Panels never cover the composer (FR-01)"
      interface:
        inputs: [{ name: "drawer state", type: "boolean", description: "open or closed" }]
        outputs: { type: "layout", description: "drawer over the message area only" }
      logic: ["the drawer is positioned in the message area's container"]
    - name: "screen parameters"
      type: "JavaScript (plugins engine, tests, audits, items)"
      purpose: "Links select their target (FR-02)"
      interface:
        inputs: [{ name: "api.params", type: "object", description: "run, uuid or report" }]
        outputs: { type: "selection", description: "the target selected, or one line that it is gone" }
      logic: ["applied once per opening"]
    - name: "work item attribution"
      type: "Python (ai/webui/src/services/items.py)"
      purpose: "Whole-UUID matching (FR-06)"
      interface:
        inputs: [{ name: "name, uuid", type: "str", description: "file name or path, and the work item" }]
        outputs: { type: "bool", description: "whether the name carries the UUID" }
      logic: ["no hexadecimal digit on either side"]
  dependencies:
    internal: ["ai/webui/static/app.js (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "P1 (FR-01): headless: drawer open, both layouts, chat region at 15 % and 85 %, window 1280x700 and 900x600, composer with six lines", expected: "no overlap of the drawer's and the composer's rectangles; Send receives the click" }
    - { scenario: "P2 (FR-02): Engine with a listed and an unlisted run; Tests with uuid and run; Audits with a report; then a redraw", expected: "selected; the line; selected; selected; a later selection by the operator stays" }
    - { scenario: "P3 (FR-02): links in the work item details", expected: "api.open with run, uuid and run, and report" }
    - { scenario: "P4 (FR-03): every chip of the seven screens in Node with the shipped manifest", expected: "a title for each known stage, status and state; none for an unknown one" }
    - { scenario: "P5 (FR-04): with a T04 document; without; output before the answer of the start request", expected: "card with path, type, status and Open; the planner action; no line lost" }
    - { scenario: "P6 (FR-04): 6000 output lines; 12000 log lines with a filter", expected: "5000 and 10000 kept; the first line names the rest; filter on the kept lines" }
    - { scenario: "P7 (FR-05): two activity answers in reverse order; openSession with an unknown id, with and without send", expected: "the newer line stays; rejected with the server's text" }
    - { scenario: "P8 (FR-05): cards of the three kinds and of a document proposal", expected: "head and target as specified; the document card unchanged" }
    - { scenario: "P9 (FR-06): names holding the UUID inside a longer hexadecimal token, at the start, at the end and between hyphens", expected: "only whole UUIDs match" }
    - { scenario: "P10 (FR-08): a file version created by a merge resolution; a locally edited file; a retired file", expected: "not backed up; backed up as local modification; relocated as before" }
    - { scenario: "P11 (FR-07): the restored rows equal the text before change-9d647a8e; the name check outside version histories; no mention in .gitignore", expected: "pass" }
    - { scenario: "P12 (FR-07): guides: layout and anchor tests; 'until then' and 'as designed' absent from guide-webui.md; the Reset list in guide-engine-operations equals _RESET_FILES", expected: "pass" }
    - { scenario: "P13 (FR-09): a port change with, in turn, an unchanged worker on an anthropic provider, a reviewer whose key cannot be read, a planner whose provider does not answer, no planner, a missing framework clone; then a change of each of these to a value with the same problem; an unchanged gate command without {targets}", expected: "saved each time, with the note (none for the unset planner), the other values unchanged in the file; refused each time; refused" }
  edge_cases:
    - "api.open with parameters while the screen is already shown selects the target again."
    - "A run whose log was deleted between listing and opening."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/core tests/engine tests/webui -q; both checkers; record counts."
    - "After: the same; no failures; P1 to P13 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (Q1) the drawer positioned over the whole chat body: P1 fails. (Q2) params.run ignored on Engine: P2 fails. (Q3) the parameter applied on every redraw: P2 fails. (Q4) the sequence number removed: P7 fails. (Q5) substring matching restored: P9 fails. (Q6) merges left out in propagate.sh: P10 fails. (Q7) the line limit removed: P6 fails. (Q8) unchanged roles checked as errors again: P13 fails. (Q9) changed roles not checked: P13 fails. If P1 runs in the smoke only, run Q1 there. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (S1) P1's sizes with screenshots; (S2) from the work item details to a run, a test run and an audit report; (S3) a walk through all eleven screens: no console error, help button opens the right section, every control has a tip; (S4) Send with the drawer open. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-a4efecdd-webui-hardening-screens.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "This is the last prompt of the queue: push, report the final suite result of the whole branch, and stop"
  files:
    - { path: "ai/webui/static/chat.js, chat-settings.js, app.css", content: "modified (FR-01, FR-05)" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js, items/screen.js, docs/screen.js, tasks/screen.js, engine/screen.js, tests/screen.js, audits/screen.js, logs/screen.js", content: "modified (FR-02 to FR-04)" }
    - { path: "ai/webui/src/plugins/tests/routes.py", content: "modified only if the plan's type and status are not delivered yet (FR-04)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-06)" }
    - { path: "ai/webui/src/services/settings.py, ai/webui/src/chat/runner.py, ai/webui/src/plugins/settings/screen.js", content: "modified (FR-09)" }
    - { path: "tests/webui/test_webui_settings.py, tests/webui/test_webui_help.py", content: "modified (the exceptions named in constraints)" }
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified (texts of FR-02 to FR-04)" }
    - { path: "bin/propagate.sh, .gitignore", content: "modified (FR-07, FR-08)" }
    - { path: "ai/webui/doc/guide-webui.md, ai/engine/doc/guide-engine-operations.md, ai/core/README.md, ai/webui/src/plugins/README.md, docs/guide-install.md", content: "modified (FR-07)" }
    - { path: "ai/governance/software-engineering/governance.md, ai/governance/software-engineering/primer.md, docs/claude/primer.md, docs/guide-orchestration.md, CLAUDE.md, README.md", content: "modified (FR-07, restored history rows only)" }
    - { path: "tests/engine/test_overwatch_removed.py", content: "modified (the exception named in constraints)" }
    - { path: "tests/webui/test_webui_hardening_screens.py, tests/engine/test_propagate_merge_blobs.py", content: "new (P1 to P13)" }
    - path: "dev/reports/report-a4efecdd-webui-hardening-screens.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with a
        table of every finding of issue-a4efecdd and its state; 2.0 Files
        changed, with the restored rows; 3.0 Test results (baseline and
        final, P1 to P13, Q1 to Q9, smoke S1 to S4); 4.0 Governance checks;
        5.0 Deviations and judgement calls; 6.0 Observations; 7.0 Session
        branch, starting commit of this prompt and all commit hashes.
        Version History row 1.0.

success_criteria:
  - "FR-01 to FR-09 met; P1 to P13 pass; Q1 to Q9 each fail their tests; smoke S1 to S4 pass"
  - "Full suite: no failures; both checkers 0 errors on dev/"
  - "The commits of this prompt touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Hardening part 2, last prompt of the queue of 2026-12-22 (after a0ffeb1d)."
```

Copyright (c) 2026 William Watson. MIT License.
