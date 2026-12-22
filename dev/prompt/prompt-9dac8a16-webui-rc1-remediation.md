Created: 2026 December 22

```yaml
prompt_info:
  id: "prompt-9dac8a16"
  task_type: "code_generation"
  source_ref: "change-9dac8a16"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-22"
  iteration: 1
  coupled_docs:
    change_ref: "change-9dac8a16"
    change_iteration: 1

context:
  purpose: >
    Remediation of the four verification audits of 2026-12-22, so that no
    medium and no security-relevant finding stays open before RC1.
  integration: >
    Base: origin/main with the four audits and this triple. No other session
    changes code. Read first: CLAUDE.md; dev/README.md §7.0, §7.1; the
    sections Findings, Observations and the probe tables of dev/audit/
    audit-6a18c2a1, audit-3da86f31, audit-a0ffeb1d and audit-a4efecdd (all
    -verification-2026-12-22.md); design-7d400678 v1.29 §6.0, §7.9, §9.1; the
    files in deliverable.files; their tests.
  knowledge_references:
    - "dev/change/change-9dac8a16-webui-rc1-remediation.md (rational.requirements FR-01 to FR-09 are normative)"
    - "dev/issue/issue-9dac8a16-webui-rc1-remediation.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation. Python 3.11 is the lowest supported version and the operator's: run the full suite with python3.11 and with the newest Python at hand; if 3.11 cannot be installed, stop and report."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, governance.md, the recipes or the checkers."
    - "Existing tests: no existing assertion changes, with these exceptions: IDS in test_h19_finding_ids of test_webui_hardening_services.py (65 characters and an id with a space are accepted now) with the assertion that follows from it; test_v5_engine_state_running_refuses in test_webui_tests_service.py (the stub follows live_run); line 159 of test_webui_settings.py (FR-08, same result). Any other conflict: leave that point out, record it in report §5.0 and go on."
    - "Front end: no inline style, inline script or innerHTML; text through textContent."
    - "No key, token or password value in any test other than obvious dummies; no real base_url."
    - "Docstrings and comments name change-9dac8a16 and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): stay on this session's branch; record the starting commit; commit and push after each FR; no merge, pull request, force-push or history rewrite."
    - "Baseline: the full suite with both Python versions before the first edit; with 3.11 the collection error of line 159 is expected."

specification:
  description: >
    FR-01 to FR-09 of change-9dac8a16 with the precisions below, in the order
    FR-08, FR-01, FR-02, FR-03, FR-04, FR-05, FR-06, FR-07, FR-09; then
    mutations, smoke and report.
  requirements:
    functional:
      - "FR-08: line 159 of test_webui_settings.py builds the text without a backslash in an f-string expression, for example format(float(re.search(...)[1]), 'g'). Compile every .py file below ai/, bin/ and tests/ with python3.11."
      - "FR-01 engine reports, audits.engine_findings. A section is the text between two dividers (a line that starts with '#', or the line '---'); its heading is the '#' line before it, if any. (a) A section that is no block of the form '## path :: name' and has text other than field lines is listed as one finding with severity unknown and the UNREADABLE text; its location is the heading without the '#' characters, else NO_LOCATION. Field lines outside a block stay a finding of their own as now. (b) In a section with a readable finding, other text is not dropped: it is appended to that finding's text, line by line, after the description; a plain '- No findings' line is not appended. (c) A report that gives no finding and holds no block with a plain '- No findings' line is listed with one finding of severity unknown, location NO_LOCATION and the text 'The report holds no readable entry; see the report.'. A heading without any text gives nothing by itself. The GUI's own recorded block stays outside all of this. The numbering F-n stays in file order; the cases of A7 and H21 stay valid."
      - "FR-01 T08 documents, audits.t08_findings: an entry that is a text is a finding with this text; an entry that is another scalar or a list is a finding with its text form. A findings value that is a list gives its entries, with the severity of the entry's own key severity, else unknown. A severity whose value is a non-empty text or mapping instead of a list gives one finding. A mapping entry is left out only when all its values are empty (the template's entry); when it has neither location nor description, its other values as 'key: value' are the text. A findings value that is missing or empty gives no finding, as now."
      - "FR-01 ids: at listing, an id is written on one line (whitespace runs become one blank, control characters are removed); an empty id gets F-n as now. When an id is used already in the report, the later finding gets '<id>#2', then '#3'. finding_of accepts every id that the view lists, of any length; anything else is 404, a value that is no text or is empty 400. check_ref splits after the report path, so an id may hold blanks; the report path ends with '.md'. The texts of the proposal tools that describe the id follow. Dispositions written with an id that holds blanks, '#', quotes or 300 characters are read back unchanged."
      - "FR-02 scope.check gets the audit folder (ai/workspace/audit/ below the project root, one constant in scope.py) as a protected folder for the worker in every mode: a write whose resolved path (case-folded, as signal files are) lies in it is refused, and so is a write other than a directory creation on a folder that holds it. The exception is an exact path in write_scope.files, which come from the T03 deliverables. The refusal text is 'write refused: <path> belongs to the audit records; only the engine and the GUI write there'. The orchestrator's own archive step and the GUI do not go through this check. _validate_write_scope keeps its behaviour for its default arguments."
      - "FR-03 module: open_plain, plain_folder, NotPlainError and the text LINKED move to ai/core/src/plainfiles.py; services/logs.py imports them under the same names, so that logs.open_plain can still be patched in the tests. ai/core/README.md names the module. engine_control.py may import it, as it imports atomic and paths; its docstring says so."
      - "FR-03 Engine screen: engine_control._log_files takes the state folder and the archive folder only when plain_folder admits them, which also leaves out an archive outside the project, and only entries that are regular files and no links. _summarise and run_log read through open_plain; a log that is replaced meanwhile counts as empty in the list and as not found in run_log (KeyError). current_log and LogFollower follow the same rules and read through open_plain. engine_control._read_text (BLOCKED.md, STOPPED.md, .complete, iteration.txt) and read_budget read through open_plain; for a link the text is '(not a regular file; not read)', so the state is still shown and the target's content is not."
      - "FR-03 git.diff for an untracked path: a symbolic link gives 'new symbolic link <path> -> <target as stored>' and nothing of the target; another file is read through open_plain; what is no regular file gives 'new file <path>: not a regular file; not shown.'."
      - "FR-03 guides: guide_files returns each guide below the resolved guide folder, and guide_text compares, after the open, the real path with the path it was given; a difference counts as a guide that is not there. A guide folder that is a link at discovery stays allowed (change-250201d5)."
      - "FR-03 trace.write refuses with TraceError '<folder> is or passes through a symbolic link; the session is kept' when plain_folder does not admit ai/workspace/trace. The files that trace.uuid_of reads follow the same rule."
      - "FR-04 one rule in providers.py for both uses. _log_url keeps every output the tests ask for and in addition cuts the path at the first ';'; a ';' in the host part gives '<url>'; without a host part a ';' is treated like '?' and '#'. binding.endpoint returns None for a base_url without a host part and for one that _log_url answers with '<url>', else the text of _log_url. Forms to test: those of audit-3da86f31 F-02 and audit-a0ffeb1d O-01. A key as a path segment is out of scope; guide-webui.md §13.0 says in one sentence that a key belongs in the key settings, never in base_url."
      - "FR-05 redaction: before rendering, every text of the session (title, messages, tool names and arguments, proposals, reasons, assessments, errors) is passed through one function that replaces the keys of the configured providers by providers.REDACTED. The keys are those that _resolve_api_key gives and, whatever the order there, a literal api_key and the value of a set api_key_env. A provider whose key cannot be read is left out; its error is not shown. Values shorter than 8 characters are not replaced (such as 'local'). Longer values are replaced first. Inside tool arguments the JSON-escaped form of a key is replaced too. Session id, work item and times are not touched, so an interrupted rendering is still recognised. The keys are read once per request, off the event loop, and appear in no log line."
      - "FR-05 confirmation of both render buttons, added sentence: 'Keys of the configured providers are replaced; other secrets typed into the chat are kept.' guide-webui.md §13.0 says the same."
      - "FR-06 security.py, after the cookie check, for GET and HEAD below /api/: an Origin header that is not the GUI's own is refused with 403 'forbidden: foreign Origin header'; a Sec-Fetch-Site header other than 'same-origin' and 'none' is refused with 403 'forbidden: request from another site'. A request without these headers is answered as now. The event stream, the pages and the static files of the GUI itself keep working in a browser (smoke R-S1)."
      - "FR-07: services/tests.engine_running uses engine_control.live_run, so a launched run counts before its first run.json. The routes that start a test run or a collect (plugins tests and logs) hold writer.LOCK from the check of the engine until the run is active; the engine start and the audit start already hold it. The event loop is never blocked while waiting for the lock, and a request that is cancelled while it waits does not leave the lock held. Runner.start stays callable as now."
      - "FR-07 engine-mcp stop_engine: engine_control.live_run with the server's own _pid_alive decides; result texts unchanged."
      - "FR-09 trailers: COMMIT_TRAILER accepts blanks and tabs between '-by' and the colon."
      - "FR-09 commit-first: a test changes the review's documents between the first path check and the one inside the lock (audit-a0ffeb1d F-07, mutation Y3)."
      - "FR-09 screens: the provider status chip of Settings has a tip for ready, not answering and not usable (help-catalogue.yaml); in the work item details the result SHIPPED has the class s-done and running the class s-run, as on the Engine screen."
      - "Guides, with a version row each: guide-webui.md §10.0 (text in another format is listed as unknown and needs a disposition; the engine's worker cannot write audit records), §13.0 (FR-04, FR-05), §17.0 (the row on links also covers Engine and Git); guide-engine-operations.md (the audit folder is protected; a run history reads no archive outside the project)."
    technical:
      language: "Python; JavaScript (ES modules); YAML; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/, ai/core/src/ and ai/engine/", "README.md document layout; GFM heading slugs"]

design:
  architecture: "One rule per subject, used wherever the subject occurs: plain files in the core, addresses in providers.py, protected folders in scope.py."
  components:
    - name: "plain files"
      type: "Module (ai/core/src/plainfiles.py)"
      purpose: "Reads that follow no link, for the core and the GUI (FR-03)"
      interface:
        inputs: [{ name: "project_root, path", type: "Path", description: "a folder or file of the project" }]
        outputs: { type: "descriptor, or folder with reason", description: "NotPlainError or a reason for a link" }
      logic: ["moved from services/logs.py without a change of behaviour"]
    - name: "audit record protection"
      type: "Rule (ai/core/src/scope.py)"
      purpose: "The worker cannot write audit records (FR-02)"
      interface:
        inputs: [{ name: "tool_name, arguments, project_root, write_scope", type: "as scope.check", description: "one tool call" }]
        outputs: { type: "Violation or None", description: "refusal with its reason" }
      logic: ["inside the folder: refused unless the deliverables name the file", "a folder that holds it: refused except for directory creation"]
    - name: "session redaction"
      type: "Function (ai/webui/src/services/trace.py)"
      purpose: "No configured key in a committed file (FR-05)"
      interface:
        inputs: [{ name: "events, keys", type: "list, list", description: "the session's events and the configured keys" }]
        outputs: { type: "list", description: "the events with the keys replaced" }
      logic: ["every text value, before escaping and rendering"]
  dependencies:
    internal: ["ai/core/src/atomic.py, paths.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-01): every report of audit-a0ffeb1d §5.2: another heading form with prose; one colon; no blanks around '::'; a paragraph without a heading; '- No findings.' then '---' or a subheading and a paragraph; an empty file; only a title", expected: "one finding of severity unknown each; Close refused until it has a disposition" }
    - { scenario: "R2 (FR-01): a complete finding followed by star bullets, by prose and by a second description line; '- No findings.' beside a finding", expected: "the text of the finding holds the additional lines; the 'No findings' line is left out" }
    - { scenario: "R3 (FR-01): T08 findings as texts, as a list, as a mapping without a list, with other keys only, the template's empty entries, no findings", expected: "each entry listed; empty entries and an empty block give nothing" }
    - { scenario: "R4 (FR-01): two and three findings with one id; ids with blanks, line breaks, '#', quotes, 300 characters; audit_ref and propose_dispositions with such ids; Close", expected: "'#2', '#3'; a disposition for the first leaves the second open; all can be recorded and read back" }
    - { scenario: "R5 (FR-02): a free-text loop run and a worker run whose worker writes, edits, moves and deletes in ai/workspace/audit/ and closed/, in another letter case, through '..' and through a link; moves ai/workspace; creates the folder; a T03 prompt whose deliverables name one file there; an audit run that archives its report", expected: "all refused; creation of the folder allowed; the named file allowed, its neighbour refused; archived as before" }
    - { scenario: "R6 (FR-03): a linked log file and a linked state or archive folder through runs, run_log, GET /api/engine/runs/{id} and the follower; an archive outside the project; a log replaced by a link between listing and reading; BLOCKED.md and context-budget.md as links", expected: "nothing of the target anywhere; the regular logs still listed; the notice text" }
    - { scenario: "R7 (FR-03): git.diff of an untracked link to a file outside, to a folder and to nothing; an untracked regular file", expected: "the line with the stored target; the content as before" }
    - { scenario: "R8 (FR-03): a guide folder replaced by a link after discovery; a guide folder that is a link at discovery", expected: "not found through read_guide and the route; readable" }
    - { scenario: "R9 (FR-03): ai/workspace/trace, and ai/workspace, as a link inside and outside the project", expected: "refused, nothing written, session kept" }
    - { scenario: "R10 (FR-04): user:KEY@host:8000/v1, KEY@host/v1, https:/u:KEY@h/v1, https://h/v1;token=KEY, omlx.local/v1;token=KEY, omlx.local/v1;u=a@b;token=KEY, https://h;token=KEY/v1, http://u:KEY@127.0.0.1:9/v1?k=KEY#KEY, http://[::1]:8000/v1, an invalid port", expected: "no KEY in _log_url, in the DEBUG lines of both live queries, in GET /api/settings/ or in the model information; ordinary addresses as before" }
    - { scenario: "R11 (FR-05): a literal key, an environment key and a keychain key (stubbed) in the title, a message, tool arguments with an escaped quote, a proposal, a reason and an error; the key 'local'; one key that is part of another; an unreadable key", expected: "no key in the file; 'local' stays; the longer one replaced whole; rendering succeeds; no key in any log line" }
    - { scenario: "R12 (FR-06): GET /api/tasks/, /api/events and HEAD with a foreign Origin, 'null', the own Origin, Sec-Fetch-Site cross-site, same-site, same-origin, none, and without these headers; a page and a static file", expected: "403 for the foreign ones, and ai/task.md unchanged; else as before" }
    - { scenario: "R13 (FR-07): a test run and a collect while only the launch record names a live run; while another thread holds writer.LOCK and then launches a run; an engine start sent during the check of a test run, 20 times with random delays; a cancelled request that waits for the lock", expected: "refused; refused after the wait, the event loop answers meanwhile; never both; the lock is free" }
    - { scenario: "R14 (FR-07): stop_engine after a run that has ended while its process still exists; for a live run", expected: "'no engine run is live', no STOP file; requested" }
    - { scenario: "R15 (FR-09): 'Co-Authored-By : x', 'Signed-off-by\\t: x', 'Stand-by mode: x' in a planner's message; the documents of a review changed between the two path checks", expected: "refused, refused, accepted; 409, nothing committed" }
    - { scenario: "R16 (FR-09): the three chips of the Providers tab; a SHIPPED, a BLOCKED and a running run in the work item details", expected: "each has a tip of the catalogue; s-done, s-blocked, s-run" }
  edge_cases:
    - "A report that a GUI user already disposed of: the recorded block stays valid; findings that are new in the view are open."
    - "A project root that is itself reached through a link stays usable (macOS /tmp and /private/tmp)."
  validation:
    - "Baseline before any edit and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python; both checkers; record counts and skips."
    - "After: no failures with either version; R1 to R16 pass; both checkers 0 errors on dev/."
    - "Mutations (not committed), each in its own copy, against the test files concerned: (W1) prose under another heading dropped: R1 fails. (W2) an empty report gives no finding: R1 fails. (W3) additional text of a finding dropped: R2 fails. (W4) text entries of T08 skipped: R3 fails. (W5) equal ids not numbered: R4 fails. (W6) the audit folder not protected: R5 fails. (W7) the protection without the exception for deliverables: R5 fails. (W8) links accepted in _log_files: R6 fails. (W9) the follower reads through a link: R6 fails. (W10) git.diff reads through a link: R7 fails. (W11) the second check of the guide path removed: R8 fails. (W12) the trace folder not checked: R9 fails. (W13) ';' not cut: R10 fails. (W14) endpoint shown without a host part: R10 fails. (W15) redaction of tool arguments removed: R11 fails. (W16) the Origin rule for GET removed: R12 fails. (W17) the Sec-Fetch-Site rule removed: R12 fails. (W18) engine_running from engine_state: R13 fails. (W19) the test routes without writer.LOCK: R13 fails. (W20) stop_engine with the launch record only: R14 fails. (W21) the second path check removed: R15 fails. Record results."
    - "Smoke (headless Chromium, stub providers and stub orchestrator, as earlier batches): (R-S1) all eleven screens load, live events arrive (a change of ai/task.md refreshes Task register) and no console error appears, opened through 127.0.0.1 and through localhost; (R-S2) Engine: a run, its live log and its history; (R-S3) Audits: a report with text in another format is listed as unknown, disposed of and closed; (R-S4) Settings: render a session that quotes a configured dummy key; the confirmation text; the file. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-9dac8a16-webui-rc1-remediation.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/core/src/plainfiles.py", content: "new (FR-03, moved functions)" }
    - { path: "ai/core/src/engine_control.py, scope.py, providers.py", content: "modified (FR-02 to FR-04)" }
    - { path: "ai/core/README.md", content: "modified (the new module, version row)" }
    - { path: "ai/engine/src/orchestrator.py, ai/engine/mcp/server.py", content: "modified (FR-02, FR-07)" }
    - { path: "ai/webui/src/security.py", content: "modified (FR-06)" }
    - { path: "ai/webui/src/chat/binding.py, tools.py, proposals.py, runner.py", content: "modified (FR-01, FR-03 to FR-05, FR-09)" }
    - { path: "ai/webui/src/services/audits.py, logs.py, help.py, git.py, tests.py, trace.py", content: "modified (FR-01, FR-03, FR-05, FR-07)" }
    - { path: "ai/webui/src/plugins/engine/routes.py, tests/routes.py, logs/routes.py, settings/screen.js, items/screen.js", content: "modified (FR-03, FR-05, FR-07, FR-09)" }
    - { path: "ai/webui/src/help-catalogue.yaml", content: "modified (texts of FR-09)" }
    - { path: "ai/webui/doc/guide-webui.md, ai/engine/doc/guide-engine-operations.md", content: "modified (sections named above)" }
    - { path: "tests/webui/test_webui_settings.py, test_webui_hardening_services.py, test_webui_tests_service.py", content: "modified (the exceptions named in constraints)" }
    - { path: "tests/webui/test_webui_rc1_remediation.py, tests/engine/test_rc1_remediation_engine.py", content: "new (R1 to R16)" }
    - path: "dev/reports/report-9dac8a16-webui-rc1-remediation.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with a
        table of every finding of issue-9dac8a16 and its state; 2.0 Files
        changed; 3.0 Test results (baseline and final per Python version, R1
        to R16, W1 to W21, smoke R-S1 to R-S4); 4.0 Governance checks; 5.0
        Deviations and judgement calls; 6.0 Observations; 7.0 Session
        branch, starting commit and all commit hashes. Version History row
        1.0.

success_criteria:
  - "FR-01 to FR-09 met; R1 to R16 pass; W1 to W21 each fail their tests; smoke R-S1 to R-S4 pass"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Last code change before the combined RC1 live check. The operator runs the suite on macOS after the merge."
```

Copyright (c) 2026 William Watson. MIT License.
