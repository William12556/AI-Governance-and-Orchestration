Created: 2026 December 23

```yaml
prompt_info:
  id: "prompt-0c72a526"
  task_type: "code_generation"
  source_ref: "change-0c72a526"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-23"
  iteration: 1
  coupled_docs:
    change_ref: "change-0c72a526"
    change_iteration: 1

context:
  purpose: >
    Correct F-01 and F-02 of audit-9981cccd, so that the findings part of the
    RC1 release gate can be met.
  integration: >
    Base: a new session branch from origin/main with audit-9981cccd merged;
    run git fetch origin first. No other session changes code. Read first:
    dev/audit/audit-9981cccd-verification-2026-12-23.md §5.1, §5.2, §8.0; the
    files in deliverable.files.
  knowledge_references:
    - "dev/change/change-0c72a526-webui-rc1-key-overlap.md (rational.requirements FR-01 and FR-02 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-0c72a526-webui-rc1-key-overlap.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push after each FR; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Files: only those in deliverable.files. Keep the change small: no refactoring beside the two functions."
    - "Existing tests: only test_j6_the_audit_index in tests/engine/test_rc1_state_reads.py may change, because it expects the behaviour of F-02. No other existing assertion or fixture changes; name a conflict in report §5.0."
    - "No key or token in a test other than obvious dummies; no real base_url."
    - "Docstrings and comments name change-0c72a526 and the FR id."
    - "Git (CLAUDE.md §4.0): record the starting commit; no merge into main, pull request, force-push or history rewrite."

specification:
  description: >
    FR-01 and FR-02 of change-0c72a526 with the precisions below; then guide,
    mutations and report.
  requirements:
    functional:
      - "FR-01 _redacted: find every occurrence of every form (REDACTED, the parts of _address_parts, the secret key) in the text, overlapping occurrences of the same form included. Join ranges that share at least one character; ranges that only touch stay separate. Replace each joined range by one REDACTED. The replacements are not searched again. Without parts the text is returned unchanged; it never raises. A prototype of the planner with this rule gives the expected results of J2 and passed 200,000 random texts; 1 MB of repeated characters took 0.6 s."
      - "FR-01: _address_parts, _without_address and the callers stay as they are."
      - "FR-02 _check_audit_scope: before the check of original_count, a file audit-index.md that exists (os.path.exists, so a dangling link does not count) but that _state_text does not return gives an error text: the file is a link or no regular file and is not read, so the audit items cannot be checked; replace it by a regular file. Both callers in run_loop then act as for a scope violation: feedback for the next iteration, no SHIP."
      - "FR-02 run_loop: the console lines at both callers do not say 'item count changed' in this case."
      - "Guide: guide-engine-operations.md §2.4: a linked audit-index.md still selects the audit recipes, and the run cannot end with SHIP until it is a regular file. A linked work-summary.txt is replaced only when the phase wrote a file outside the state folder (audit §5.3). Next free version row, in the form that test P12 expects."
    technical:
      language: "Python; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of the changed files"]

design:
  architecture: "No new function is needed; two existing functions change."
  components:
    - name: "_redacted"
      type: "Function (ai/core/src/providers.py)"
      purpose: "Error text without the key and the credential parts of the address (FR-01)"
      interface:
        inputs: [{ name: "text, provider", type: "str, provider", description: "as now" }]
        outputs: { type: "str", description: "the text with one REDACTED for each joined range" }
      logic: ["all occurrences of all forms", "join overlapping ranges", "replace once"]
    - name: "_check_audit_scope"
      type: "Function (ai/engine/src/orchestrator.py)"
      purpose: "No SHIP while the index exists but is not read (FR-02)"
      interface:
        inputs: [{ name: "state_dir, original_count, log", type: "as now", description: "as now" }]
        outputs: { type: "str or None", description: "the error text, or None" }
      logic: ["exists but not read: error text", "else as now"]
  dependencies:
    internal: []
    external: []

testing:
  unit_tests:
    - { scenario: "L1 (FR-01): redact of both provider classes with the rows of the table in audit §5.2; the key 'abcdefghij' with the part 'k=abcdefgh' and the text 'k=abcdefghij'; a part that overlaps the end of the key; two parts that overlap each other; a form that overlaps itself; two matches that only touch; a second pass", expected: "no character of a match remains; one REDACTED for each joined range, two for matches that touch; the second pass changes nothing in these cases" }
    - { scenario: "L1, random: at least 5,000 texts over a small alphabet with a fixed seed, address parts and a key over the same alphabet, against a check that marks the covered characters one by one", expected: "the text without REDACTED equals the uncovered characters" }
    - { scenario: "L2 (FR-01): main_async for the three provider kinds with a key from api_key_env, base_url with '?key=' and the beginning of the key, and a stub server that answers 401 with 'Incorrect API key=' and the whole key", expected: "neither the key nor the rest of it in log, BLOCKED.md, console or blocked detail" }
    - { scenario: "L3 (FR-02): audit-index.md as a link to an index with open items, to one with all items checked and to a text without items, from the start; the first one also made during the work and during the review; the reviewer answers SHIP", expected: "exit code 1, no .complete, nothing archived; one warning; review-feedback.txt names the file and not the target; no text of the target anywhere" }
    - { scenario: "L3, unchanged cases: a regular index with all items checked; with open items; missing; a dangling link", expected: "SHIP; no SHIP; loop recipes and SHIP; the same" }
  edge_cases:
    - "A loop run whose audit-index.md appears as a link during the run does not end with SHIP either."
  validation:
    - "Baseline and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python, without other load; both checkers; record counts and skips."
    - "Mutations (not committed), each in its own copy: (U1) the former re.sub, longest first: L1 and L2 fail. (U2) the search goes on after the end of a match instead of one character later: L1 fails. (U3) ranges that touch are joined: L1 fails. (U4) the new check of _check_audit_scope removed: L3 fails. (U5) the check after 'if original_count is None': L3 fails. (U6) os.path.lexists instead of os.path.exists: L3 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-0c72a526-webui-rc1-key-overlap.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-02)" }
    - { path: "ai/engine/doc/guide-engine-operations.md", content: "modified (§2.4, version row)" }
    - { path: "tests/engine/test_rc1_state_reads.py", content: "modified (L1 to L3 added; test_j6_the_audit_index)" }
    - path: "dev/reports/report-0c72a526-webui-rc1-key-overlap.md"
      content: >
        New short report in the README.md layout. Sections: 1.0 Summary; 2.0
        Files changed; 3.0 Test results (baseline and final per Python
        version, L1 to L3, U1 to U6); 4.0 Governance checks; 5.0 Deviations
        and judgement calls; 6.0 Observations; 7.0 Session branch, starting
        commit and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 and FR-02 met; L1 to L3 pass; U1 to U6 each fail their tests"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Last code change before the combined RC1 live check. The operator runs the suite on macOS after the merge; the audit session of audit-9981cccd verifies this change only."
```

Copyright (c) 2026 William Watson. MIT License.
