Created: 2026 December 9

```yaml
prompt_info:
  id: "prompt-866fc4ca"
  task_type: "debug"
  source_ref: "change-866fc4ca"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-09"
  iteration: 1
  coupled_docs:
    change_ref: "change-866fc4ca"
    change_iteration: 1

context:
  purpose: >
    In Over/under, keep the context panel at least 260 px high at every chat
    divider position, so Work items and Documents stay usable. Remediates
    issue-866fc4ca (operator live check of change-b93e1a9b in Safari).
  integration: >
    State: main at or after edb2edc. ai/webui/static/app.css: ':root{...
    --hdr:46px;--chf:.6}' (line 11) and 'body.stack aside{grid-row:3;
    grid-column:1/-1;width:auto;height:calc((100vh - var(--hdr)) *
    var(--chf));...}' (line 43); the fill screen rules of change-ea3a0388
    and change-b93e1a9b (.fill, .fill.split, the @container (max-height:
    90px) rule). ai/webui/static/app.js: DEFAULTS split 0.6, the stored
    share clamped to 0.15 to 0.85, applyLayout sets --chf, the #split
    pointer handler. Existing tests to keep passing unchanged:
    test_webui_screens.py line 248 (app.js sets no inline style except
    setProperty('--chf'...)), the split.js constant checks (lines 189-197),
    the fill screen CSS checks of change-ea3a0388 and change-b93e1a9b (T13
    of test_webui_documents_proposals.py), and the app.js checks of
    test_webui_chat_routes.py.
  knowledge_references:
    - "dev/change/change-866fc4ca-context-panel-minimum.md"
    - "dev/issue/issue-866fc4ca-context-panel-minimum.md"
    - "dev/reports/report-b93e1a9b-webui-documents-proposals.md §3.3 (layout matrix method)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: change only ai/webui/static/app.css, ai/webui/static/app.js (only if needed) and tests/webui/test_webui_screens.py (added cases only; every existing assertion keeps passing unchanged)."
    - "No inline style attribute; app.js may set only CSS custom properties through setProperty, as today. No change to Side by side, the list share divider or the screens."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Two requirements with the tests under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (minimum context panel) In Over/under (body.stack), the chat region's height is the smaller of (100vh - header) x share and (100vh - header - CONTEXT_MIN), never below 0, with CONTEXT_MIN = 260px as a CSS custom property (--ctxmin) in :root. The stored share is not changed, so a taller window gives the chat its share again. When the chat region is collapsed (Hide), nothing changes. Comment: change-866fc4ca (issue-866fc4ca)."
      - "FR-02 (usable at the top) With the chat divider at its highest position, in windows of 1440x900, 1280x600 and 1280x500, in Over/under, on Work items and on Documents, with and without a selection: the screen head is fully visible; at least the list header and one full row are visible and the row can be clicked (elementFromPoint at its centre is inside the row); with a selection, the details heading is fully visible; FR-13 of change-b93e1a9b still holds (every part ends at or above the panel's content bottom). In Side by side nothing changes."
    technical:
      language: "CSS; JavaScript only if needed; Python (tests)"
      version: "Current Safari, Chrome and Firefox; Python 3.11+"
      standards: ["Existing style of app.css"]

design:
  architecture: "One CSS rule and one custom property."
  components:
    - name: "stack layout rule"
      type: "module"
      purpose: "Bound the chat region so the context panel keeps --ctxmin"
      interface:
        inputs: [{ name: "--chf, --hdr, --ctxmin", type: "CSS", description: "custom properties" }]
        outputs: { type: "-", description: "layout" }
        raises: []
      logic: ["height: max(0px, min(share height, 100vh - header - ctxmin))"]
  dependencies:
    internal: ["app.css"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): app.css", expected: ":root defines --ctxmin:260px; 'body.stack aside' height uses min() with calc(100vh - var(--hdr) - var(--ctxmin)) and max(0px, ...); the existing CSS assertions still pass" }
    - { scenario: "T2 (FR-01): app.js", expected: "unchanged, or any change only through setProperty of a custom property (line 248 check holds)" }
  edge_cases:
    - "No Node test runner; the layout is verified by the measurement below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; record counts."
    - "After the change: the same command; no new failures; T1 and T2 pass; both checkers 0 errors on dev/."
    - "Browser measurement (headless Chromium, not committed), fixture with 40 work items and 40 documents, light and dark: the FR-02 matrix (3 windows x 2 screens x with and without a selection at chat share 0.85, Over/under), plus the change-b93e1a9b layout matrix at chat 0.15 and 0.45 (unchanged results expected) and Side by side at 1280x600 (unchanged). Record each cell, before (at the baseline) and after."
    - "Mutation check (not committed), full offline suite: (M1) remove the min() bound: T1 fails. Record the result."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-866fc4ca-context-panel-minimum.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for the front end, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/static/app.css", content: "modified (FR-01)" }
    - { path: "ai/webui/static/app.js", content: "modified only if needed" }
    - { path: "tests/webui/test_webui_screens.py", content: "added cases" }
    - path: "dev/reports/report-866fc4ca-context-panel-minimum.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Measurement before and after (full matrix), test
        results, M1; 4.0 Governance checks; 5.0 Deviations (or 'None'); 6.0
        Observations, including what the operator should check in Safari;
        7.0 Session branch, starting commit and all commit hashes. Complete
        in one commit: no placeholders.

success_criteria:
  - "FR-01 and FR-02 met in every cell; T1, T2 pass; M1 fails T1"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch and all hashes"

notes: "Remediation round of change-b93e1a9b (governance P02.11), found in the operator's live check in Safari 2026-12-09. The operator checks in Safari before merging fast-forward only; one verification audit then covers change-b93e1a9b's remediation."
```

Copyright (c) 2026 William Watson. MIT License.
