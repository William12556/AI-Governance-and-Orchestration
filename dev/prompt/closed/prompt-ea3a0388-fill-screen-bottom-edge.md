Created: 2026 December 4

```yaml
prompt_info:
  id: "prompt-ea3a0388"
  task_type: "debug"
  source_ref: "change-ea3a0388"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-04"
  iteration: 1
  coupled_docs:
    change_ref: "change-ea3a0388"
    change_iteration: 1

context:
  purpose: >
    Make the Work items and Documents screens fit entirely inside the
    context panel, so the last list row and the last details card can
    always be scrolled fully into view. Remediates issue-ea3a0388
    (audit-7517d2b2 F-01 and the operator's bottom-edge finding).
  integration: >
    Line numbers at main a5d9f32. ai/webui/static/app.css: 'main{overflow:auto;padding:18px 22px 40px}'
    (:22); .fill, .fill>*, .fill>.tscroll (min-height:90px), .fill>.details
    (:75-77); .tscroll and '.tscroll thead th' (:80-81);
    'main:has(> .fill){padding-bottom:18px;overflow:hidden}' (:82);
    .splitbar (margin 6px 0) and the .fill.split rules (:86-90); .card
    (:52) and the gap-top class used for cards in the details area.
    ai/webui/static/split.js: splitPane (share --split on the container).
    Screens: ai/webui/src/plugins/items/screen.js (head, table card,
    status note, details), ai/webui/src/plugins/docs/screen.js (head,
    table card, details). tests/webui/test_webui_screens.py asserts these
    CSS facts, which must stay true: '.tscroll thead th' has
    position:sticky, top:0, background:var(--bg); '.tscroll' has
    padding-top:0; 'main:has(> .fill)' has overflow:hidden;
    '.fill.split>.splitbar{display:block}'; '.fill.split>.tscroll' has
    flex:var(--split...; '.fill.split>.details' has flex:calc(1 -
    var(--split...; '.splitbar' has height:6px and cursor:row-resize.
    audit-7517d2b2 F-01 measured: over/under, chat 0.85, no selection, the
    list card ends 20 px below the panel.
  knowledge_references:
    - "dev/change/change-ea3a0388-fill-screen-bottom-edge.md"
    - "dev/issue/issue-ea3a0388-fill-screen-bottom-edge.md"
    - "dev/audit/audit-7517d2b2-verification-2026-12-04.md F-01"
    - "dev/reports/report-7517d2b2-list-details-split.md §3.0 (measurement method)"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: change only ai/webui/static/app.css, ai/webui/static/split.js (only if the measurement shows it is needed) and tests/webui/test_webui_screens.py (added cases only; every existing assertion keeps passing unchanged)."
    - "No change to the screens' content, the server, the chat region or the Dashboard. No inline style attribute; no external library."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Do not fix anything outside FR-01 and FR-02. Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Two requirements with the tests under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (fit) First measure, at main a5d9f32, which parts of a fill screen end below the context panel (main) and by how much, at the positions of the validation matrix; record the causes in the report. Then change app.css (and split.js only if needed) so that every part of a fill screen (head, list card, status note, divider, details area) ends at or above the panel's content bottom, at any chat divider position (0.15 to 0.85) and list share (0.15 to 0.85), in both layouts, with and without a selection. The list may shrink to any height; the head stays visible. Comment: change-ea3a0388 (audit-7517d2b2 F-01)."
      - "FR-02 (scroll to end) In that state the list's last row and the details area's last card can be scrolled fully into view: after scrolling each to its end, the bottom edge of the last row (or of the last card including its border) is within the scroll area's visible box."
    technical:
      language: "CSS; JavaScript only if needed; Python (tests)"
      version: "Current Safari, Chrome and Firefox; Python 3.11+"
      standards: ["Existing style of app.css"]

design:
  architecture: "CSS rules of the fill screen only."
  components:
    - name: "fill screen rules"
      type: "module"
      purpose: "Bound every part of a fill screen to the context panel"
      interface:
        inputs: [{ name: "none", type: "-", description: "CSS" }]
        outputs: { type: "-", description: "layout" }
        raises: []
      logic: ["no minimum height or margin that can push a part below the panel"]
  dependencies:
    internal: ["app.css", "split.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): app.css", expected: "'.fill>.tscroll' sets no min-height above 0 (or the rule permits shrinking to 0); all existing CSS assertions of test_webui_screens.py still pass" }
    - { scenario: "T2 (FR-01): any further rule changed or added for FR-01", expected: "one static assertion per changed fact, named in the report" }
  edge_cases:
    - "No Node test runner; the layout is verified by the measurement below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; record counts."
    - "After the change: the same command; no new failures; T1 and T2 pass."
    - "Browser measurement (headless Chromium, not committed), fixture of 60 work items and 60 documents, window 1440x900, light and dark: for Work items and Documents, over/under with chat share 0.15, 0.45 and 0.85, and side by side; each with no selection and with a selection at list share 0.15, 0.45 and 0.85: record the bottom of each part against the panel's content bottom (all must be at or above it) and, after scrolling the list and the details area to their ends, the bottom of the last row and of the last card against their scroll area's visible bottom (all must be inside). Repeat the before-state of audit-7517d2b2 F-01 (chat 0.85, no selection) and show it fixed. No console message. Record the full matrix in the report."
    - "Mutation check (not committed), full offline suite: (M1) restore min-height:90px on '.fill>.tscroll': T1 fails. Record the result."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-ea3a0388-fill-screen-bottom-edge.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for the front end, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/static/app.css", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/static/split.js", content: "modified only if needed" }
    - { path: "tests/webui/test_webui_screens.py", content: "added cases" }
    - path: "dev/reports/report-ea3a0388-fill-screen-bottom-edge.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Measurement before the change (causes) and after (full
        matrix), test results, M1; 4.0 Governance checks; 5.0 Deviations
        (or 'None'); 6.0 Observations, including what the operator should
        check in the browser; 7.0 Session branch, starting commit and all
        commit hashes.

success_criteria:
  - "FR-01 and FR-02 met in every cell of the measurement matrix; T1, T2 pass; M1 fails T1"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch and all hashes"

notes: "Remediation round of change-7517d2b2 (governance P02.11). The operator checks in GTach before merging fast-forward only; one verification audit then covers change-7517d2b2 and change-ea3a0388."
```

Copyright (c) 2026 William Watson. MIT License.
