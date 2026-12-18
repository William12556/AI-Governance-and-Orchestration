Created: 2026 December 18

```yaml
prompt_info:
  id: "prompt-ad2cccfe"
  task_type: "code_generation"
  source_ref: "change-ad2cccfe"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-18"
  iteration: 1
  coupled_docs:
    change_ref: "change-ad2cccfe"
    change_iteration: 1

context:
  purpose: >
    Remediation round of change-ed2e387d (audit-ed2e387d F-01): _log_url
    must not log a query or fragment credential that follows an '@' in a
    no-netloc URL.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/core/src/providers.py (_log_url and its two callers);
    tests/webui/test_webui_archived_review.py (R2, R3);
    tests/webui/test_webui_hardening_archived.py (Q1, Q2);
    dev/audit/audit-ed2e387d-verification-2026-12-18.md §6.3, §8.0.
  knowledge_references:
    - "dev/change/change-ad2cccfe-log-url-at-in-query.md (rational.requirements and technical_details.proposed_behavior are normative)"
    - "dev/issue/issue-ad2cccfe-log-url-at-in-query.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No design, governance, template, checker or README change."
    - "Existing tests: no existing assertion changes except the R2 expectations for 'user:pa?ss@127.0.0.1/v1' and 'user:pa#ss@127.0.0.1/v1', which become '<url>' (permitted). Any other conflict: stop."
    - "Docstrings and comments of changed code name change-ad2cccfe and FR-01; providers.py's module docstring gains a change-ad2cccfe paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 as written in change-ad2cccfe."
  requirements:
    functional:
      - "FR-01 _log_url no-netloc branch: at = url.rfind('@'); cuts = [i for i in (url.find('?'), url.find('#')) if i != -1]; if at != -1 and cuts and min(cuts) < at: return '<url>'; then the existing body unchanged. The outputs listed in change-ad2cccfe technical_details.proposed_behavior must hold."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src"]

design:
  architecture: "One guard in one branch of one function."
  components:
    - name: "_log_url"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "No credential for a no-netloc URL whose query or fragment holds '@' (FR-01)"
      interface:
        inputs: [{ name: "url", type: "str", description: "the query URL" }]
        outputs: { type: "str", description: "'<url>' when '?' or '#' precedes the last '@'; else the host and path after the last '@'" }
      logic: ["guard before the existing no-netloc body"]
  dependencies:
    internal: ["providers"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): _log_url for 'omlx.local/v1?u=a@b&token=s3cret', 'omlx.local/v1#a@b&token=s3cret', 'omlx.local/v1?token=s3c@ret', 'user:s3cret@omlx.local/v1?u=a@b&token=s3cret'", expected: "'<url>' each" }
    - { scenario: "T2 (FR-01): _log_url for 'user:s3cret@127.0.0.1/v1/models/m1', 'user:pa/ss@127.0.0.1/v1', 'http:/user:s3cret@127.0.0.1/v1', 'omlx.local/v1?token=s3cret#f'", expected: "'127.0.0.1/v1/models/m1', '127.0.0.1/v1', '127.0.0.1/v1', 'omlx.local/v1'" }
    - { scenario: "T3 (FR-01): both live queries with base_url 'omlx.local/v1?u=a@b&token=s3cret', DEBUG capture of all loggers", expected: "no record at any level holds 's3cret' or 'token='" }
    - { scenario: "T4: R2 with the two permitted expectation changes; Q1, Q2, R3 unchanged", expected: "pass" }
  edge_cases:
    - "A no-netloc URL with '@' only in the path and no '?' or '#': current body (text after the last '@')."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; T1 to T4 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) the guard removed: T1 and T3 fail. (M2) the guard compares with url.find('@') (first '@') instead of the last: T1 fails for 'user:s3cret@omlx.local/v1?u=a@b&token=s3cret'. (M3) only '?' considered (no '#'): T1 fails for the fragment case. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-ad2cccfe-log-url-at-in-query.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core) for FR-01, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01)" }
    - { path: "tests/webui/test_webui_archived_review.py", content: "modified (R2 permitted expectations; T1 to T3 added)" }
    - path: "dev/reports/report-ad2cccfe-log-url-at-in-query.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with the permitted R2 change); 3.0 Test
        results (baseline and final counts, T1 to T4, M1 to M3); 4.0
        Governance checks; 5.0 Deviations; 6.0 Observations; 7.0 Session
        branch, starting commit and all commit hashes. Version History row
        1.0. Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 met; T1 to T4 pass; M1 to M3 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-ed2e387d (P02.11). Its verification audit closes the round; any remaining finding goes to dev/task.md."
```

Copyright (c) 2026 William Watson. MIT License.
