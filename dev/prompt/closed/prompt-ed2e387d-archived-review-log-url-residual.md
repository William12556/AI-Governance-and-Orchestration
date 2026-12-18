Created: 2026 December 18

```yaml
prompt_info:
  id: "prompt-ed2e387d"
  task_type: "code_generation"
  source_ref: "change-ed2e387d"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-18"
  iteration: 1
  coupled_docs:
    change_ref: "change-ed2e387d"
    change_iteration: 1

context:
  purpose: >
    Close audit-dc05ba17 F-01 (open_review writes to an archived session),
    O-01 (_log_url residual for malformed base_url forms), O-04 (composer
    disabled style) and O-05 (stale test docstring).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/webui/src/chat/runner.py (open_review, _check_writable,
    open_item); ai/core/src/providers.py (_log_url);
    ai/webui/static/app.css (lines with .composer textarea and the
    :disabled rules); tests/webui/test_webui_load_error_log.py;
    tests/webui/test_webui_hardening_archived.py (Q1, Q2, Q4 styles);
    tests/webui tests that exercise POST /api/reviews (find them with grep);
    dev/audit/audit-dc05ba17-verification-2026-12-18.md §6.1, §6.3, §6.4, §9.0;
    dev/design/design-7d400678-web-gui.md §9.1.
  knowledge_references:
    - "dev/change/change-ed2e387d-archived-review-log-url-residual.md (rational.requirements FR-01 to FR-05 are normative)"
    - "dev/issue/issue-ed2e387d-archived-review-log-url-residual.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: no existing assertion changes except FR-04 in tests/webui/test_webui_load_error_log.py (permitted). Any other conflict: stop."
    - "Docstrings and comments of changed code name change-ed2e387d and the FR id; each changed file's module docstring or header comment gains a change-ed2e387d paragraph (app.css: header comment line)."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-05 as written in change-ed2e387d, with the precisions below."
  requirements:
    functional:
      - "FR-01 open_review work(): immediately after 'entry, _ = self.open_item(uuid)', call self._check_writable(entry). The RequestError propagates (409); nothing is appended; no reply starts."
      - "FR-02 _log_url no-netloc branch: s = url.rsplit('@', 1)[-1]; s = s.split('#', 1)[0].split('?', 1)[0]; return s. Examples: 'user:pa/ss@127.0.0.1/v1' -> '127.0.0.1/v1'; 'user:pa?ss@127.0.0.1/v1' -> '127.0.0.1/v1'; 'user:pa#ss@127.0.0.1/v1' -> '127.0.0.1/v1'; 'http:/user:s3cret@127.0.0.1/v1' -> '127.0.0.1/v1'; the Q1 examples of test_webui_hardening_archived.py give the same outputs as now."
      - "FR-03 app.css: add the rule '.composer textarea:disabled,.ctool select:disabled{opacity:.65;cursor:not-allowed}' after '.composer textarea:focus-visible{…}'."
      - "FR-04 tests/webui/test_webui_load_error_log.py: replace the docstring paragraph on the P1 deviation with one stating that since change-ed2e387d (and change-dc05ba17) every record is checked for every input; P1 checks caplog.records for all inputs (remove the SCHEMELESS_USERINFO branch; the constant may stay as a parameter value)."
      - "FR-05 design-7d400678 v1.22: the §9.1 sentence replaced as written in change-ed2e387d FR-05; Version History row '| 1.22 | 2026-12-18 | §9.1 archived-session write refusal: opening a review included; the stated exceptions (change-ed2e387d; audit-dc05ba17 F-01) |'; Status line amended with '2026-12-18 (v1.22)'. No other design text."
    technical:
      language: "Python; CSS; Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/chat, ai/core/src and ai/webui/static"]

design:
  architecture: "No new module; one call in open_review, one branch body in _log_url, one CSS rule, one test edit, one design sentence."
  components:
    - name: "ChatService.open_review"
      type: "Python method (ai/webui/src/chat/runner.py)"
      purpose: "Refuse an archived session before any write (FR-01)"
      interface:
        inputs: [{ name: "body", type: "dict", description: "{uuid, stage}" }]
        outputs: { type: "tuple[int, dict]", description: "unchanged; RequestError 409 for an archived session" }
      logic: ["_check_writable(entry) right after open_item"]
    - name: "_log_url"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "No credential for any no-netloc form (FR-02)"
      interface:
        inputs: [{ name: "url", type: "str", description: "the query URL" }]
        outputs: { type: "str", description: "the text after the last '@', without query and fragment" }
      logic: ["rsplit at the last '@' first, then cut '#' and '?'"]
  dependencies:
    internal: ["chat.runner", "providers", "app.css"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-01): an archived item session of a work item whose stage needs approval (set up as audit-dc05ba17 probe P-B); POST /api/reviews", expected: "409 with the _check_writable message; the session folder byte-identical; the provider not called; after Restore the same request gives 201" }
    - { scenario: "R2 (FR-02): _log_url for 'user:pa/ss@127.0.0.1/v1', 'user:pa?ss@127.0.0.1/v1', 'user:pa#ss@127.0.0.1/v1', 'http:/user:s3cret@127.0.0.1/v1'", expected: "'127.0.0.1/v1' each" }
    - { scenario: "R3 (FR-02): both live queries with base_url 'user:pa?ss@127.0.0.1/v1' and 'http:/user:s3cret@127.0.0.1/v1', DEBUG capture", expected: "no record at any level holds 'pa?ss', 'user:', 's3cret'" }
    - { scenario: "R4 (FR-03): static check of app.css", expected: "the rule present once" }
    - { scenario: "R5 (FR-04): P1 of test_webui_load_error_log.py", expected: "passes with all records checked for all four inputs" }
  edge_cases:
    - "An archived session with an existing open review (not reachable after FR-01): open_review still gives 409."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; R1 to R5 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) the _check_writable call removed from open_review: R1 fails. (M2) _log_url back to the change-dc05ba17 order (cut '#' and '?' before the '@' cut): R2 or R3 fails. (M3) the CSS rule removed: R4 fails. (M4) the SCHEMELESS_USERINFO branch restored in P1 with _log_url mutated as in M2: R5 or R3 fails (record which). Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-ed2e387d-archived-review-log-url-residual.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for FR-01 and FR-03, fix(core) for FR-02, test(webui) for tests and FR-04, docs(dev) for FR-05, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/providers.py", content: "modified (FR-02)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-03)" }
    - { path: "tests/webui/test_webui_load_error_log.py", content: "modified (FR-04)" }
    - { path: "tests/webui/test_webui_archived_review.py", content: "new (R1 to R4)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-05 only)" }
    - path: "dev/reports/report-ed2e387d-archived-review-log-url-residual.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with the permitted FR-04 assertion
        change); 3.0 Test results (baseline and final counts, R1 to R5, M1
        to M4); 4.0 Governance checks; 5.0 Deviations; 6.0 Observations; 7.0
        Session branch, starting commit and all commit hashes. Version
        History row 1.0. Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-05 met; R1 to R5 pass; M1 to M4 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Final bundle before the combined live check. No smoke is required; the live check covers the composer style."
```

Copyright (c) 2026 William Watson. MIT License.
