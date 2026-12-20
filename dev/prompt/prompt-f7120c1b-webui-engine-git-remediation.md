Created: 2026 December 20

```yaml
prompt_info:
  id: "prompt-f7120c1b"
  task_type: "code_generation"
  source_ref: "change-f7120c1b"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-20"
  iteration: 1
  coupled_docs:
    change_ref: "change-f7120c1b"
    change_iteration: 1

context:
  purpose: >
    Remediation round of change-4ada53af: audit-4ada53af F-01 (selected
    paths reach git as pathspecs) and F-02 (the worker can write and delete
    STOP and STOPPED.md).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/audit/audit-4ada53af-verification-2026-12-20.md §4.1, §4.4,
    §8.0 F-01 and F-02 (probe P-1); ai/webui/src/services/git.py (GIT_ENV,
    run, check_paths, commit_locked, diff, diff_stat); ai/core/src/scope.py
    (SIGNAL_FILES, signal_files and their use in check);
    ai/engine/src/orchestrator.py (where STOP and STOPPED.md are written and
    removed by the engine itself); tests/webui/test_webui_git.py (V16, V18);
    tests/engine/test_engine_stop.py; the existing scope tests in
    tests/engine or tests/core for SIGNAL_FILES.
  knowledge_references:
    - "dev/change/change-f7120c1b-webui-engine-git-remediation.md (rational.requirements FR-01 and FR-02 are normative)"
    - "dev/issue/issue-f7120c1b-webui-engine-git-remediation.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Scope: F-01 and F-02 only; audit F-03 to F-12 are for the hardening batch; list anything else you notice in report §6.0."
    - "Docstrings and comments of changed code name change-f7120c1b and the FR id."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 and FR-02 as written in change-f7120c1b, with the precisions below. Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 git.py: GIT_ENV gains 'GIT_LITERAL_PATHSPECS': '1'. Check that every git command of the service still works with literal pathspecs (status, diff, diff-stat, add, commit, rm --cached, log, rev-list, fetch, push, pull --rebase, rebase --continue and --abort); none uses a pattern. Record the check in report §5.0."
      - "FR-02 scope.py: SIGNAL_FILES gains 'STOP' and 'STOPPED.md'. Confirm that the orchestrator's own writes and removals of both files (stop_requested, _record_stop, _remove_stale_stop, reset_state) and engine_control (request_stop, force_stop, start) do not pass through scope.check, so they keep working; if one does, stop and report."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/services/ and ai/core/src/"]

design:
  architecture: "No new module. One environment variable and two signal-file names."
  components:
    - name: "GIT_ENV"
      type: "Python constant (ai/webui/src/services/git.py)"
      purpose: "Literal pathspecs for every git command of the service (FR-01)"
      interface:
        inputs: [{ name: "paths", type: "list[str]", description: "validated status entries" }]
        outputs: { type: "git process environment", description: "GIT_LITERAL_PATHSPECS=1 added" }
      logic: ["git treats each path after '--' as a literal name"]
    - name: "SIGNAL_FILES"
      type: "Python constant (ai/core/src/scope.py)"
      purpose: "Protect STOP and STOPPED.md from worker writes and deletes (FR-02)"
      interface:
        inputs: [{ name: "tool call path", type: "str", description: "a worker write or delete target" }]
        outputs: { type: "scope violation", description: "refused when it names a signal file" }
      logic: ["the existing signal-file check covers the two new names"]
  dependencies:
    internal: ["ai/webui/src/services/git.py", "ai/core/src/scope.py"]
    external: []

testing:
  unit_tests:
    - { scenario: "S1 (FR-01): temporary repository with a.md and b.md modified and an untracked file ':!zz'; commit([':!zz'])", expected: "the commit contains only ':!zz'; a.md and b.md stay modified and unstaged" }
    - { scenario: "S2 (FR-01): untracked files '*.md' and ':(glob)x' besides a modified a.md; commit(['*.md']) and diff of ':(glob)x' and of '*.md'", expected: "only '*.md' committed, a.md untouched; each diff shows only the named file" }
    - { scenario: "S3 (FR-02): scope.check for a worker write tool and a delete or move tool naming <state_dir>/STOP and <state_dir>/STOPPED.md (also in another letter case on a case-insensitive check, as for the other signal files)", expected: "refused as a scope violation, as for review-result.txt" }
    - { scenario: "S4 (FR-02): a stub loop run in which the worker tries to delete STOP written by the operator", expected: "the tool call is refused; the run stops at the next check point with rc 4" }
  edge_cases:
    - "The engine's own STOP handling (V1 to V5 of change-4ada53af) keeps passing."
  validation:
    - "Baseline: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no new failures; S1 to S4 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (P1) GIT_LITERAL_PATHSPECS removed: S1 and S2 fail. (P2) 'STOP' removed from SIGNAL_FILES: S3 and S4 fail. (P3) 'STOPPED.md' removed from SIGNAL_FILES: S3 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-f7120c1b-webui-engine-git-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) and fix(core) for code, test(...) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/services/git.py", content: "modified (FR-01)" }
    - { path: "ai/core/src/scope.py", content: "modified (FR-02)" }
    - { path: "tests/webui/test_webui_git.py", content: "modified (S1, S2; new tests only)" }
    - { path: "tests/engine/test_engine_stop.py", content: "modified (S3, S4; new tests only)" }
    - path: "dev/reports/report-f7120c1b-webui-engine-git-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, S1 to S4, P1 to P3); 4.0 Governance checks; 5.0 Deviations
        (including the FR-01 and FR-02 checks); 6.0 Observations; 7.0
        Session branch, starting commit and all commit hashes. Version
        History row 1.0.

success_criteria:
  - "FR-01 and FR-02 met; S1 to S4 pass; P1 to P3 each fail their tests"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-4ada53af (P02.11). The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows (P02.10.1)."
```

Copyright (c) 2026 William Watson. MIT License.
