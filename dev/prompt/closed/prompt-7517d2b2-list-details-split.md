Created: 2026 December 4

```yaml
prompt_info:
  id: "prompt-7517d2b2"
  task_type: "debug"
  source_ref: "change-7517d2b2"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-04"
  iteration: 1
  coupled_docs:
    change_ref: "change-7517d2b2"
    change_iteration: 1

context:
  purpose: >
    On the Work items and Documents screens the list pushes the details
    panel out of view (operator check in GTach). Divide the context panel
    between list and details with a draggable divider so both stay
    visible (requirements FR-01-08). Remediates issue-7517d2b2.
  integration: >
    Line numbers at main 61d87d8. ai/webui/static/app.css: shell grid,
    'main{overflow:auto;padding:18px 22px 40px}' (:22), the chat divider
    #split (:33, :44-46), the FR-01-08 rules .fill, .fill>.tscroll,
    .fill>.details (:74-77), the header rules .tscroll and '.tscroll
    thead th' (:80-81), 'main:has(> .fill)' (:82). ai/webui/static/app.js:
    preferences in localStorage inside try/catch (:14-32), the chat
    divider drag (:149-160) as the model for a pointer drag; screens are
    ES modules loaded with import(). ai/webui/src/plugins/items/screen.js
    builds head, tableCard ('card tscroll'), status note and details into
    a 'fill' container (:100-117); ai/webui/src/plugins/docs/screen.js
    the same (:105-111). tests/webui/test_webui_screens.py:
    test_t13_static_checks (SCREENS and app.js: no external URL, no
    innerHTML, screens export render), test_b82_t9_table_header_rule
    (asserts '.tscroll thead th{...position:sticky...top:0...background:var(--bg)}'
    and '.tscroll{...padding-top:0...}' in app.css), test_b82_t9_docs_screen
    and test_b82_t9_items_links_open_docs (string checks of the two
    screens). The CSP is default-src 'self': a module under /static/ may
    be imported by a screen.
  knowledge_references:
    - "dev/change/change-7517d2b2-list-details-split.md"
    - "dev/issue/issue-7517d2b2-list-details-split.md"
    - "dev/requirements/requirements-7d400678-web-gui.md FR-01-04, FR-01-08"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: create and change only ai/webui/static/split.js (new), ai/webui/static/app.css, ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/docs/screen.js and tests/webui/test_webui_screens.py (added cases only; every existing assertion, including the two header rules and the string checks of test_b82_t9_*, must keep passing unchanged)."
    - "Front end: plain JavaScript ES module and CSS; no external library; no innerHTML; no inline script or style attribute (set sizes through CSS custom properties with element.style.setProperty, as app.js does for --chf)."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit any other document."
    - "Do not fix anything outside FR-01 to FR-04. Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Four requirements with the tests under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (bounded screen) When the active screen's root is a 'fill' container, the screen is exactly as high as the context panel and the panel itself does not scroll; only the list and the details part scroll. Applies in both shell layouts and at any chat divider position."
      - "FR-02 (helper) ai/webui/static/split.js exports splitPane(container, list, details, key): it places a horizontal divider (6 px, cursor row-resize, the style of the chat divider #split) between list and details; while details has no child elements the divider is hidden and the list takes the full height; otherwise the list gets the share s of the height below the screen head and the details the rest, each with overflow auto; dragging the divider sets s within 0.15 to 0.85; s defaults to 0.45 and is remembered in localStorage under 'aigo.split.' + key inside try/catch (defaults without storage). Keyboard: the divider is focusable and the up and down arrow keys change s by 0.05. Comment: change-7517d2b2."
      - "FR-03 (screens) items/screen.js uses splitPane with key 'items' (list: the table card; details: the details panel; the status note stays with the list) and docs/screen.js with key 'docs'. Selecting, deselecting, filtering and re-fetching keep the current share. Nothing else in the screens changes."
      - "FR-04 (tests) Add the cases under testing.unit_tests. Docstrings name change-7517d2b2."
    technical:
      language: "JavaScript (ES modules); CSS; Python (tests)"
      version: "Current Safari, Chrome and Firefox; Python 3.11+"
      standards: ["Existing module style of app.js and the screens"]

design:
  architecture: "One shared front-end module under /static/ imported by both screens; CSS bounds the fill container to the context panel."
  components:
    - name: "splitPane"
      type: "function"
      purpose: "List and details with a draggable divider"
      interface:
        inputs: [{ name: "container, list, details, key", type: "HTMLElement, HTMLElement, HTMLElement, string", description: "screen parts and storage key" }]
        outputs: { type: "object", description: "optional update() for the screens to call after changing details" }
        raises: []
      logic: ["hide divider without details", "apply share via a CSS custom property", "pointer drag and arrow keys", "remember share per key"]
  dependencies:
    internal: ["app.css", "items/screen.js", "docs/screen.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "T1 (FR-02): static checks of ai/webui/static/split.js", expected: "exports splitPane; no external URL; no innerHTML; localStorage only inside try; key prefix 'aigo.split.'; bounds 0.15 and 0.85; default 0.45" }
    - { scenario: "T2 (FR-03): items/screen.js and docs/screen.js", expected: "each imports splitPane from '/static/split.js' and calls it with key 'items' and 'docs' respectively; existing string checks pass unchanged" }
    - { scenario: "T3 (FR-01): app.css", expected: "the rule that bounds a fill screen (main has no scrolling when its child is a fill container) is present; the two header rules of test_b82_t9_table_header_rule are unchanged" }
    - { scenario: "T4 (all): add split.js to the files of test_t13_static_checks", expected: "passes" }
  edge_cases:
    - "No Node test runner is available; layout is verified by the browser measurement below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; record counts."
    - "After the change: the same command; no new failures; all new tests pass."
    - "Browser measurement (headless Chromium, not committed), on a fixture project with 60 work items and 60 documents, window 1440x900: for each screen, in over/under (default chat 60 %) and side by side, with a row selected: the details panel's top edge is within the context panel and its height is at least 25 % of the panel; the context panel (main) has no vertical scroll; dragging the divider changes both parts and the share survives a reload; with no selection the list uses the full height; dark appearance; no console message. Record the measured values in the report."
    - "Mutation check (not committed), full offline suite: (M1) splitPane removed from items/screen.js: T2 fails; (M2) bounding rule removed from app.css: T3 fails; (M3) localStorage used outside try: T1 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-7517d2b2-list-details-split.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for the front end, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/static/split.js", content: "new (FR-02)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-01, FR-02)" }
    - { path: "ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/docs/screen.js", content: "modified (FR-03)" }
    - { path: "tests/webui/test_webui_screens.py", content: "added cases (FR-04)" }
    - path: "dev/reports/report-7517d2b2-list-details-split.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md (H1, Created line, Table of Contents of the H2 sections
        with GitHub heading slugs, numbered sections, '---' separators,
        Return to Table of Contents links except after Version History,
        Version History table, final '---' and the line 'Copyright (c) 2026
        William Watson. MIT License.'). Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline, final, new tests, M1 to M3,
        browser measurement); 4.0 Governance checks; 5.0 Deviations (or
        'None'); 6.0 Observations, including what the operator should check
        in the browser; 7.0 Session branch, starting commit and commit
        hashes.

success_criteria:
  - "FR-01 to FR-04 implemented; T1 to T4 pass; M1 to M3 fail their tests"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged"
  - "Browser measurement recorded and meeting the stated values"
  - "git diff touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists branch and hashes"

notes: "The operator checks both screens in GTach with Show closed before merging fast-forward only. The 2a audit (change-b82c3087) is not affected; this change gets its own verification audit."
```

Copyright (c) 2026 William Watson. MIT License.
