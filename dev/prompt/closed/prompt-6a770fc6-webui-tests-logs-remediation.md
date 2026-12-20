Created: 2026 December 20

```yaml
prompt_info:
  id: "prompt-6a770fc6"
  task_type: "code_generation"
  source_ref: "change-6a770fc6"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-20"
  iteration: 1
  coupled_docs:
    change_ref: "change-6a770fc6"
    change_iteration: 1

context:
  purpose: >
    Remediation round of change-c33c9452: audit-c33c9452 F-01 (false pass on
    long output lines), F-02 (link containment, CON-06), F-03 ('@' targets)
    and F-04 (backslash in patterns).
  integration: >
    Base: origin/main at or after the commit that adds this prompt (change-c33c9452
    merged). A session implementing change-4ada53af runs in parallel; it does
    not change the files of this prompt. Read first:
    dev/audit/audit-c33c9452-verification-2026-12-19.md §4.1, §4.2, §8.0 (F-01
    to F-04 with their probes P-1 to P-3); ai/webui/src/services/tests.py
    (validate_targets, Runner.start, _line, _flush, _command, _run,
    _terminate); ai/webui/src/services/logs.py (_segments, fixed_part, _inside,
    listing, files, read); tests/webui/test_webui_tests_service.py and
    tests/webui/test_webui_logs.py; dev/README.md §7.1.
  knowledge_references:
    - "dev/change/change-6a770fc6-webui-tests-logs-remediation.md (rational.requirements FR-01 to FR-04 are normative)"
    - "dev/issue/issue-6a770fc6-webui-tests-logs-remediation.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Scope: F-01 to F-04 only; audit F-05 to F-09 and F-11 are for the hardening batch; list anything else you notice in report §6.0."
    - "Docstrings and comments of changed code name change-6a770fc6 and the FR id; each changed module's docstring gains a change-6a770fc6 paragraph."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-04 as written in change-6a770fc6, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 tests.py: replace readline() with chunked reads (proc.stdout.read(65536)) and a line splitter that keeps the pending partial line; at end of stream the pending text is a final line. Treat '\\r' as a line end as well as '\\n' (progress bars). A line longer than MAX_LINE = 8192 characters is cut to 8192 characters plus ' [line cut]' before it is published and recorded; the pending buffer never holds more than MAX_LINE + one chunk. Wrap the body of _command and of _run so that any exception other than asyncio.CancelledError raised by the operator's cancel calls _terminate() on the current process (if any), sets record status 'error' and message '<step>: <ExceptionType>: <first line of the message>', and writes the record in the existing finally path. The initial status is no longer 'pass': start with status 'running' in memory and set pass only after every step completed with exit 0; the written start record keeps its current form apart from that status value. A cancellation keeps status cancelled."
      - "FR-02 logs.py: _inside(real_root, path) stays for project containment. listing() records, for each listed file, the root that admitted it: the real path of ai/ or of the admitting readable path for pattern files; the real path of the state folder or of loop.log_archive_dir for engine logs. A file is listed only when Path(file).resolve() is that root or below it (is_relative_to). read() repeats the check for the file it opens, using the root from the listing, and opens the resolved path. A link to a file below the same root stays allowed."
      - "FR-03 tests.py validate_targets: refuse an entry starting with '@' with TestRunError, message 'targets: <entry>: must not start with @', status 400, field targets, next to the unchanged leading '-' check."
      - "FR-04 logs.py: a log pattern or readable path containing '\\' is listed in errors as '<value>: backslash not allowed' and not used. _segments splits on '/' only."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/services/"]

design:
  architecture: "No new module. Changes inside the two services."
  components:
    - name: "Runner output reading and error handling"
      type: "Python (ai/webui/src/services/tests.py)"
      purpose: "No line limit failure; no false pass; no orphaned process group (FR-01)"
      interface:
        inputs: [{ name: "proc.stdout", type: "asyncio.StreamReader", description: "merged command output" }]
        outputs: { type: "lines and the run record", description: "published and recorded output; final status" }
      logic: ["chunked read; split on \\n and \\r; cut long lines; any exception -> terminate group, status error"]
    - name: "Log root containment"
      type: "Python (ai/webui/src/services/logs.py)"
      purpose: "CON-06 for links (FR-02, FR-04)"
      interface:
        inputs: [{ name: "patterns, readable paths, state and archive folders", type: "configuration", description: "allowed roots" }]
        outputs: { type: "file list", description: "files whose real path lies below their admitting root" }
      logic: ["record the admitting root; check the resolved path against it in listing and read; refuse backslashes"]
  dependencies:
    internal: ["ai/webui/src/services/tests.py", "ai/webui/src/services/logs.py"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-01): run command prints a 70,000-byte line, then 'ok', then exits 1; and the same in prepare", expected: "status fail (run) or error (prepare) with exit codes recorded; the long line recorded cut with ' [line cut]'; 'ok' recorded; no process of the group left" }
    - { scenario: "R2 (FR-01): output with '\\r' progress updates and no newline for 200 KB", expected: "lines split at '\\r'; the run ends with its real status" }
    - { scenario: "R3 (FR-01): an exception injected in _command (monkeypatched create_subprocess_exec raising OSError after start is recorded, and a patched reader raising RuntimeError mid-run)", expected: "status error with '<step>: <Type>: ...' message; the group terminated; the runner idle afterwards" }
    - { scenario: "R4 (FR-02): logs/x.log -> ../.env (git-ignored) with readable_paths [logs/]; ai/state/engine_1.LOG -> ../../.env; logs/y.log -> logs/real.log", expected: "x.log and engine_1.LOG not listed and refused by read; y.log listed" }
    - { scenario: "R5 (FR-03): targets '@args' with files '@args' and 'args'", expected: "400 field targets; no command run" }
    - { scenario: "R6 (FR-04): pattern 'logs\\\\y.txt' and readable path 'logs\\\\'", expected: "both in errors; the root file 'logs\\y.txt' not listed" }
  edge_cases:
    - "A chunk boundary inside a multi-byte UTF-8 character: decode with an incremental decoder so the character is not replaced."
  validation:
    - "Baseline: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no new failures; R1 to R6 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (N1) readline() with the default limit restored: R1 fails. (N2) the exception handler of _command removed: R3 fails. (N3) the initial status 'pass' restored: R3 fails. (N4) the admitting-root check replaced by the project check: R4 fails. (N5) the '@' refusal removed: R5 fails. (N6) _segments splitting on '\\' again and the backslash refusal removed: R6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-6a770fc6-webui-tests-logs-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/services/tests.py", content: "modified (FR-01, FR-03)" }
    - { path: "ai/webui/src/services/logs.py", content: "modified (FR-02, FR-04)" }
    - { path: "tests/webui/test_webui_tests_service.py", content: "modified (R1 to R3, R5; new tests only)" }
    - { path: "tests/webui/test_webui_logs.py", content: "modified (R4, R6; new tests only)" }
    - path: "dev/reports/report-6a770fc6-webui-tests-logs-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, R1 to R6, N1 to N6); 4.0 Governance checks; 5.0 Deviations;
        6.0 Observations; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-04 met; R1 to R6 pass; N1 to N6 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-c33c9452 (P02.11). The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows (P02.10.1)."
```

Copyright (c) 2026 William Watson. MIT License.
