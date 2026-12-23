Created: 2026 December 23

```yaml
prompt_info:
  id: "prompt-9981cccd"
  task_type: "code_generation"
  source_ref: "change-9981cccd"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-23"
  iteration: 1
  coupled_docs:
    change_ref: "change-9981cccd"
    change_iteration: 1

context:
  purpose: >
    Correct F-01 to F-03 of audit-ee853b77 at their cause, so that the
    findings part of the RC1 release gate can be met.
  integration: >
    Base: origin/main with audit-ee853b77 merged; run git fetch origin and
    git merge --no-edit origin/main first. No other session changes code.
    Read first: CLAUDE.md; dev/README.md §7.0, §7.1;
    dev/audit/audit-ee853b77-verification-2026-12-23.md §5.1 to §5.3, §8.0,
    §9.0; the files in deliverable.files; their tests.
  knowledge_references:
    - "dev/change/change-9981cccd-webui-rc1-state-reads-and-addresses.md (rational.requirements FR-01 to FR-03 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-9981cccd-webui-rc1-state-reads-and-addresses.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No change to dev/design/, dev/requirements/, dev/task.md, dev/audit/, governance.md, the recipes or the checkers."
    - "Existing tests: no existing assertion or fixture changes. A conflict: leave that point out, record it in report §5.0 and go on."
    - "The texts of FR-01 to FR-03 in the change are the measure, not only the places named here. Search all of ai/engine/src/ for reads of, appends to and copies from the state folder, and all callers that format a provider's error. List every one found, with its treatment, in report §5.0. Name one outside deliverable.files in report §6.0."
    - "No key or token in a test other than obvious dummies; no real base_url."
    - "Docstrings and comments name change-9981cccd and the FR id."
    - "Git (CLAUDE.md §4.0): your session branch, or a new one if the old one was deleted; record the starting commit; commit and push after each FR; no merge into main, pull request, force-push or history rewrite."
    - "Baseline: the full suite with python3.11 and with the newest Python before the first edit."

specification:
  description: >
    FR-01 to FR-03 of change-9981cccd with the precisions below, in the order
    FR-02, FR-03, FR-01, guides; then mutations and report.
  requirements:
    functional:
      - "FR-02 rule: redact(text) of both provider classes replaces, in one pass and longest first, the secret key (as now) and the credential parts of the address by REDACTED. One module function gives these parts for base_url and for the text form of client.base_url. Raw parts: the text after '?' up to '#' or the end; after '#' up to the end; after each ';' up to the next '/', '?', '#' or the end, wherever it stands. For each raw part: the part itself, its items split at '&' and ';', and the value after the first '=' of each. For each of these also the percent-decoded and the percent-encoded form. Forms of fewer than four characters are left out. A provider without such parts and without a secret returns the text unchanged. redact never raises."
      - "FR-02 _without_address: compares after redact, so the redacted forms of base_url and of client.base_url count as the address too. The messages for all addresses of ADDRESSES in tests/engine/test_rc1_gate_engine.py stay exactly as they are. A prototype of the planner with this rule passed these 15 forms; use it as a hint, not as a specification."
      - "FR-02 callers: every place that formats an exception of a provider or of omlx_admin passes the text through redact, tracebacks included. The planner found no place that does not (orchestrator._completion_with_retry, stream, binding.models, runner.load_state, load_model and the reply error); confirm it."
      - "FR-03 omlx_admin.load_state: a listing that is no mapping, or whose 'models' is no list, lists no model: state unknown, no exception. This also corrects GET /api/chat/model."
      - "FR-03 runner: _ask_bound sets held['until'] to now plus BOUND_TTL in a finally, so an error is kept no longer than an answer. The key of bound_models is built without sorting and accepts every value and key that yaml.safe_load can return, an alias to its own collection included; equal configurations in the same order give equal keys."
      - "FR-01 rule: one function in orchestrator.py reads a state file through engine_control.read_state_file. It returns the text (UTF-8 with replacement, line ends normalised), or None when the file is absent, is a link or is no regular file; for the last two it logs one warning that names the file and never the target or its text. All reads of the state folder in orchestrator.py use it; gates.syntax_check follows the same rule. It passes no project root: the engine works in its state folder also when that folder is a link (change, out_of_scope)."
      - "FR-01 effects of a link that differ from an absent file: BLOCKED.md that exists as a link blocks as now, and the log and the console show engine_control.NOT_READ in place of its text. STOP as a link stops as now: requester 'unknown', empty text, and the time of the link itself (lstat). audit-report.md as a link: nothing is archived. work-summary.txt as a link counts as absent also in _synthesize_work_summary, so that the manifest of the observed writes replaces it (write_state) and the gates do not pass without a manifest."
      - "FR-01 appends: _annotate_blocked_return and _append_observed_manifest leave out a file that is a link."
      - "FR-01 copies: _archive_report, the copy of the index and archive_prior_logs take the bytes from one read that follows no link and write them to a destination that does not exist yet (os.path.lexists); times and mode are kept as now. An entry that is a link is left out with a warning. With the project root, given by main_async, they copy nothing from a state folder for which engine_control.linked_folder is true; one warning gives the reason. New parameters are optional, so that existing calls keep their meaning."
      - "Guides: guide-webui.md §17.0, the row about links: the engine too follows no link in its state folder; §10.0: the sentence 'Every text below the Findings heading is listed.' gets its exception, a heading that has a subheading below it (audit O-07). guide-engine-operations.md §3.0, 'Keys in error text': the query, the fragment and ';' parameters of base_url are replaced too. §2.0: links in the state folder are not read, and an audit report in a linked state folder is not archived. Next free version row in each."
    technical:
      language: "Python; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of the changed files", "README.md document layout; GFM heading slugs"]

design:
  architecture: "One function each for the engine's state files and for the parts of an address that an error must not show."
  components:
    - name: "state file reader"
      type: "Function (ai/engine/src/orchestrator.py)"
      purpose: "Read a state file without following a link (FR-01)"
      interface:
        inputs: [{ name: "path", type: "str", description: "a file in the state folder" }]
        outputs: { type: "str or None", description: "the text; None for absent, link or no regular file" }
      logic: ["engine_control.read_state_file", "one warning without the target"]
    - name: "address parts"
      type: "Function (ai/core/src/providers.py)"
      purpose: "The parts of base_url that no error shows (FR-02)"
      interface:
        inputs: [{ name: "urls", type: "str", description: "base_url and the client's address" }]
        outputs: { type: "list of str", description: "longest first, four characters or more" }
      logic: ["query, fragment, ';' parameters", "items and values", "decoded and encoded forms", "never raises"]
  dependencies:
    internal: ["ai/core/src/engine_control.py, plainfiles.py (unchanged)"]
    external: []

testing:
  unit_tests:
    - { scenario: "J1 (FR-02): the three provider kinds with a dummy in a ';' parameter, a query and a fragment, plain and percent-encoded, against a stub server that answers 404, 401 and 500 without and with the request path, the item or only the value in its text; await_ready, complete, stream where supported, main_async up to BLOCKED.md", expected: "the dummy in no exception text, echo line, engine log with traceback, BLOCKED.md, console, blocked detail or chat error; status code and host still shown where they are now" }
    - { scenario: "J2 (FR-02): redact with a secret and address parts that overlap; a part that equals a piece of REDACTED; a query '?k=v'; an address without parts; a base_url that urlsplit refuses", expected: "one replacement each, none inside a replacement; text unchanged for the third and fourth; no exception" }
    - { scenario: "J3 (FR-02): GET and POST /api/chat/model and the model list of the GUI with such an address and a server that repeats it", expected: "the dummy in no answer" }
    - { scenario: "J4 (FR-03): model lists 5, true, 1.5, a string, a mapping, null, missing; the server answers correctly afterwards; an unexpected error in the evaluation", expected: "200 and unknown at once; the right state after BOUND_TTL; the error is not kept longer than BOUND_TTL; GET /api/chat/model 200" }
    - { scenario: "J5 (FR-03): ai/config.yaml with keys 1 and b in one mapping, a date as a key, an alias to its own list", expected: "200; the kept answer is used for an unchanged file" }
    - { scenario: "J6 (FR-01): each state file that the engine reads, in turn, as a link to a file outside with a marker text, in a loop run, a worker run and an audit run with a stub provider that records its requests", expected: "the marker in no log, console output, archive or request; one warning names the file; BLOCKED.md blocks, STOP stops with requester unknown; a linked work-summary.txt does not let a gate pass without a manifest; no target changed" }
    - { scenario: "J7 (FR-01): earlier logs, audit-index.md and audit-report.md as links; a dangling link at the destination; regular files", expected: "links left out; the dangling link's target not created; regular files archived byte for byte with their times" }
    - { scenario: "J8 (FR-01): the state folder, and ai/, as a link; a project root reached through a link; a state folder outside the project", expected: "a loop run works, nothing copied into an archive, one warning; archived as now in the other two cases" }
  edge_cases:
    - "A state file that another process replaces while it is read (engine_control.read_state_file opens it again)."
    - "Windows line ends and invalid UTF-8 in a state file: no exception."
  validation:
    - "Baseline before any edit and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python, without other load; both checkers; record counts and skips."
    - "After: no failures with either version; J1 to J8 pass; both checkers 0 errors on dev/."
    - "Mutations (not committed), each in its own copy, against the test files concerned: (X1) redact without the address parts: J1 fails. (X2) only the whole part, without items and values: J1 fails. (X3) without the decoded and encoded forms: J1 fails. (X4) replacements in turn instead of one pass: J2 fails. (X5) load_state without its check: J4 fails. (X6) the end time set without finally: J4 fails. (X7) the key with sort_keys: J5 fails. (X8) each read of a state file with open(), in turn: J6 fails. (X9) STOP or BLOCKED.md as a link ignored, each in turn: J6 fails. (X10) a linked work-summary.txt counted as present in _synthesize_work_summary: J6 fails. (X11) each append without its check: J6 fails. (X12) each copy with shutil.copy2 from the path: J7 fails. (X13) the check of the linked folder removed: J8 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-9981cccd-webui-rc1-state-reads-and-addresses.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/engine/src/orchestrator.py, gates.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-02)" }
    - { path: "ai/webui/src/chat/runner.py, omlx_admin.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/chat/binding.py", content: "modified only if an error text there is not redacted (FR-02)" }
    - { path: "ai/webui/doc/guide-webui.md, ai/engine/doc/guide-engine-operations.md", content: "modified (sections named above, version rows)" }
    - { path: "tests/engine/test_rc1_state_reads.py, tests/webui/test_webui_rc1_addresses.py", content: "new (J1 to J8)" }
    - path: "dev/reports/report-9981cccd-webui-rc1-state-reads-and-addresses.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary, with the
        state of FR-01 to FR-03; 2.0 Files changed; 3.0 Test results
        (baseline and final per Python version, J1 to J8, X1 to X13); 4.0
        Governance checks; 5.0 Deviations and judgement calls, with the list
        of all state reads, appends, copies and error texts and their
        treatment; 6.0 Observations; 7.0 Session branch, starting commit and
        all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-03 met; J1 to J8 pass; X1 to X13 each fail their tests"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Last code change before the combined RC1 live check. The operator runs the suite on macOS after the merge; the audit session of audit-ee853b77 verifies this change only."
```

Copyright (c) 2026 William Watson. MIT License.
