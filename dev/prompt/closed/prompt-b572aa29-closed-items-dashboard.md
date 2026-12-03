Created: 2026 December 3

```yaml
prompt_info:
  id: "prompt-b572aa29"
  task_type: "debug"
  source_ref: "change-b572aa29"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-03"
  iteration: 1
  coupled_docs:
    change_ref: "change-b572aa29"
    change_iteration: 1

context:
  purpose: >
    A closed work item (all its documents in closed/) must not appear in
    the Dashboard's Waiting for you list or notices, and is never inactive.
    Remediates issue-b572aa29 (found in the operator's browser check of
    change-1577d969 in GTach).
  integration: >
    Line numbers at main de7a797. ai/webui/src/services/items.py: _build
    (:155-184) sets inactive (:166) from last activity and current_stage,
    and closed (:178) as 'bool(item.documents) and all(d.closed ...)'.
    ai/webui/src/services/status.py: dashboard (:52-104) builds waiting
    over all items (:66-84; approval and ready entries per item), the
    pipeline over open_items (:86), and notices (:92-101: inactive items
    :96-98, item anomalies :99-100, report warnings :101).
    tests/webui/test_webui_services.py: fixture 'project' and tests T5 to
    T9 of change-1577d969.
  knowledge_references:
    - "dev/change/change-b572aa29-closed-items-dashboard.md"
    - "dev/issue/issue-b572aa29-closed-items-dashboard.md"
    - "dev/change/change-1577d969-webui-dashboard-items.md; dev/prompt/closed/prompt-1577d969-webui-dashboard-items.md FR-03, FR-04"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Source changes are limited to ai/webui/src/services/items.py and status.py; test changes to adding cases in tests/webui/test_webui_services.py (and the fixture helper tests/webui/fixture_project.py if a closed item at an approval stage needs to be added; existing assertions unchanged)."
    - "Amendment 1 (operator decision 2026-12-03): in tests/webui/test_webui_services.py, test_t8_notices (change-1577d969 T8) may be changed so that item ddddddd4 also has one active document (it is then open and its anomaly notice is still asserted); the total notice count changes only if the added document requires it. No other existing assertion changes."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Do not fix anything outside FR-01 and FR-02. Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Two requirements with the tests under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 items.py _build: inactive is false when the item is closed (same closed rule as :178). Comment: change-b572aa29."
      - "FR-02 status.py dashboard: the approval and ready entries of Waiting for you, the inactive notices and the item anomaly notices consider only items that are not closed. Engine, git, pipeline and report-warning behaviour unchanged. Comment: change-b572aa29."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards: ["PEP 8; existing module style"]

design:
  architecture: "No new modules; local edits at the sites in context.integration."
  components:
    - name: "dashboard"
      type: "function"
      purpose: "Dashboard data without closed items in waiting and notices"
      interface:
        inputs: [{ name: "project_root, manifest, work", type: "Path, Manifest, dict", description: "unchanged" }]
        outputs: { type: "dict", description: "unchanged keys" }
        raises: []
      logic: ["filter items by not closed before building waiting and item notices"]
  dependencies:
    internal: ["services.items", "services.status"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01, FR-02): fixture item with every document in closed/, at an approval stage (no approvals recorded), committed more than 7 days ago, with an anomaly (a document closed with a non-complete status)", expected: "items(): listed with closed true and inactive false; dashboard(): no waiting entry and no notice naming its uuid" }
    - { scenario: "T2 (FR-02): the same fixture with one document of that item moved back to the active folder", expected: "the item is not closed; its approval entry and notices appear as before (rule of change-1577d969 unchanged for open items)" }
  edge_cases:
    - "Use tmp_path; set commit dates with GIT_COMMITTER_DATE as in the existing T6."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; both checkers unchanged."
    - "Mutation check (not committed), full offline suite: (M1) inactive ignores closed: T1 fails; (M2) waiting built over all items: T1 fails; (M3) anomaly notices over all items: T1 fails. Record results and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-b572aa29-closed-items-dashboard.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for the source, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-02)" }
    - { path: "tests/webui/test_webui_services.py (and tests/webui/fixture_project.py if needed)", content: "modified (tests)" }
    - path: "dev/reports/report-b572aa29-closed-items-dashboard.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline, final, new tests, M1 to M3);
        4.0 Governance checks; 5.0 Deviations (or 'None'); 6.0 Observations;
        7.0 Session branch, starting commit and commit hashes.

success_criteria:
  - "FR-01 and FR-02 implemented; T1 and T2 pass; M1 to M3 fail T1"
  - "Full suite: no failures beyond the baseline; both checkers unchanged"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch and hashes"

notes: "Amendment 1 (operator decision 2026-12-03): the first session (branch claude/determined-galileo-2v1ar2, report v1.0) stopped because FR-02 conflicts with test_t8_notices; rule confirmed: a closed item adds no notice of any kind. Resume on that branch: keep its commit; implement FR-01, FR-02, the T8 change of amendment 1, T1, T2 and M1 to M3; add a version row to the report; then close this prompt. The operator checks the Dashboard in GTach after the fix, then merges fast-forward only. One verification audit then covers change-1577d969 and change-b572aa29."
```

Copyright (c) 2026 William Watson. MIT License.
