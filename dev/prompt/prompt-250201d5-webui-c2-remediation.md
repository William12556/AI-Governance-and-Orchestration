Created: 2026 December 21

```yaml
prompt_info:
  id: "prompt-250201d5"
  task_type: "code_generation"
  source_ref: "change-250201d5"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-21"
  iteration: 1
  coupled_docs:
    change_ref: "change-250201d5"
    change_iteration: 1

context:
  purpose: >
    Remediation round of change-9d647a8e (audit-9d647a8e F-01, F-02, O-01):
    test line on the chat's acceptance review card, symlink-safe guide
    discovery, api.openSession with session ids.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Batch B1
    (change-af917615) runs in parallel and changes chat/runner.py,
    chat/proposals.py, chat/tools.py (new tools), services/items.py,
    services/status.py and adds plugins; do not edit those files except
    tools.py guide_files. Read first: CLAUDE.md; dev/README.md §7.1;
    dev/audit/audit-9d647a8e-verification-2026-12-21.md §5.1, §7.0, §11.0
    O-01; dev/reports/report-9d647a8e-webui-help-guides-overwatch-parity.md;
    ai/webui/static/chat.js (reviewCard, openItem, openSession, loadSession,
    the drawn-data comparison); ai/webui/static/app.js (api.openSession);
    ai/webui/src/chat/tools.py (guide_files); ai/webui/src/chat/sessions.py
    (ID_PATTERN); ai/webui/src/chat/reviews.py (review.engine set for a
    stage without evidence); ai/webui/src/plugins/items/routes.py
    (/activity); ai/webui/src/services/status.py (test_line);
    tests/webui/test_webui_help.py and test_webui_parity.py.
  knowledge_references:
    - "dev/change/change-250201d5-webui-c2-remediation.md (rational.requirements FR-01 to FR-03 are normative)"
    - "dev/issue/issue-250201d5-webui-c2-remediation.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit at least once per FR; fix your own test failures; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files."
    - "Existing tests: no existing assertion changes; any conflict: stop."
    - "chat.js must still return exactly { openItem } from initChat (existing test)."
    - "Front end: no inline style, inline script or innerHTML; text through textContent."
    - "Docstrings and comments name change-250201d5 and the FR id."
    - "Low findings and observations outside this scope: report §6.0, one line each; do not fix them."
    - "Git (CLAUDE.md §4.0): session branch from origin/main; record the starting commit; commit and push; do not merge, open a pull request, force-push or rewrite history."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: >
    FR-01 to FR-03 of change-250201d5 with the precisions below, in the
    order FR-02, FR-01, FR-03; then mutations, smoke and report.
  requirements:
    functional:
      - "FR-02 tools.guide_files: for each entry of a guide folder, accept it only when entry.suffix == '.md', not entry.is_symlink(), entry.is_file(), and entry.resolve() lies inside folder.resolve() (the folder itself may be a link; containment is checked against its resolved path). Skipped entries are not listed and not served; GET /api/help/guide answers 404 for them; read_guide reports them unknown."
      - "FR-01 items routes: GET /api/items/activity?uuid= adds test_line: status.test_line(project_root, uuid) (import only; status.py unchanged). chat.js: when a session is loaded, for each review event whose review.engine is set (stage without evidence, the acceptance stage of design §7.4) and whose uuid is a valid 8-hex id, fetch /api/items/activity?uuid=<uuid> once per load (one request per distinct uuid); keep the lines in a map that is part of the drawn data, so a new line redraws. reviewCard shows the line ('Tests: …' exactly as returned) below the engine line, for every review state. A failed fetch shows 'Tests: not available (<message>)'. Cards of stages with evidence are unchanged."
      - "FR-03 app.js api.openSession(id, focus): ids matching ^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})$ open that existing session; 'new' (no suffix) keeps opening a new session; an 8-hex id keeps opening the work item's session. chat.js openItem(x, focus): when x matches the session-id pattern, call the internal openSession(x, focus) and, with focus.send, send the text in that session (as openItem already does for item sessions); other values unchanged. 'project' through openItem(null) stays valid."
    technical:
      language: "Python; JavaScript (ES modules)"
      version: "Python 3.11+"
      standards: ["Existing style of ai/webui/src/ and ai/webui/static/"]

design:
  architecture: "Three local fixes: guide discovery filter, activity field and card line, session-id branch in openItem and openSession."
  components:
    - name: "guide discovery"
      type: "Python function (ai/webui/src/chat/tools.py guide_files)"
      purpose: "Only regular guide files inside the guide folders (FR-02)"
      interface:
        inputs: [{ name: "project_root, manifest", type: "path, Manifest", description: "project and model" }]
        outputs: { type: "dict[str, Path]", description: "guide name to path" }
      logic: ["skip symlinks; check resolved containment"]
    - name: "review card test line"
      type: "JavaScript (ai/webui/static/chat.js reviewCard) and route field (plugins/items/routes.py)"
      purpose: "FR-15-08 on the chat card (FR-01)"
      interface:
        inputs: [{ name: "uuid", type: "str", description: "work item id of the review" }]
        outputs: { type: "DOM", description: "'Tests: …' line on the card" }
      logic: ["fetch activity once per load; line in drawn data"]
    - name: "openSession by id"
      type: "JavaScript (app.js api.openSession, chat.js openItem)"
      purpose: "Open existing sessions by id (FR-03)"
      interface:
        inputs: [{ name: "id, focus", type: "str, object", description: "session id or uuid; optional {send}" }]
        outputs: { type: "Promise", description: "the session opened in the chat region" }
      logic: ["session-id pattern first, then 'new', then uuid"]
  dependencies:
    internal: ["ai/webui/src/services/status.py (read only)"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-02): guide folder with a regular guide, a symlink to a file outside the project, a symlink to a project file, a symlink to a folder; the guide folder itself a symlink to a real folder", expected: "only the regular guide listed (and the guides of the linked folder); GET /api/help/guide 404 for each link; read_guide unknown" }
    - { scenario: "R2 (FR-01): /api/items/activity with and without a test run", expected: "test_line equal to status.test_line" }
    - { scenario: "R3 (FR-01, static or node with a stub DOM): reviewCard of a review with engine set and a line in the map; of a review without engine", expected: "'Tests: …' line shown; no line" }
    - { scenario: "R4 (FR-01): loadSession with two acceptance reviews of one uuid and one of another", expected: "two activity requests" }
    - { scenario: "R5 (FR-03, node with stubs): api.openSession('item-1a2b3c4d'), ('new-5e6f7a8b', {send: 'x'}), ('project'), ('new'), ('1a2b3c4d')", expected: "existing sessions opened (and x sent); project; a new session; the item session" }
    - { scenario: "R6 (FR-03): ids 'item-XYZ', 'new-', '../x'", expected: "not treated as session ids (existing behaviour for other values)" }
    - { scenario: "R7: initChat still returns exactly { openItem }; no innerHTML in the changed scripts", expected: "pass" }
  edge_cases:
    - "A review with engine set but an invalid uuid: no request, no line."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; both checkers; record counts."
    - "After: the same; no new failures; R1 to R7 pass; both checkers 0 errors."
    - "Mutations (not committed), each in its own copy, full offline suite: (N1) is_symlink check removed: R1 fails. (N2) containment check removed and is_symlink kept: R1 still passes only if the symlinked-folder case is covered; record. (N3) test line not shown: R3 fails. (N4) session-id branch removed from openItem: R5 fails. Record results."
    - "Smoke (headless Chromium, stub providers, as earlier batches): (S1) an acceptance review card shows 'Tests: 5 passed, 1 failed (date)' for a seeded run, and 'Tests: none recorded' for another item; (S2) api.openSession('new-<hex>', {send}) from the console opens that session and sends the text; (S3) a symlinked guide is absent from the Help screen list."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-250201d5-webui-c2-remediation.md dev/prompt/closed/ when done; leave the issue and change documents active"
  files:
    - { path: "ai/webui/src/chat/tools.py", content: "modified (FR-02, guide_files only)" }
    - { path: "ai/webui/src/plugins/items/routes.py", content: "modified (FR-01, activity test_line)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-01, FR-03)" }
    - { path: "ai/webui/static/app.js", content: "modified (FR-03)" }
    - { path: "tests/webui/test_webui_c2_remediation.py", content: "new (R1 to R7)" }
    - path: "dev/reports/report-250201d5-webui-c2-remediation.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final, R1 to R7, N1 to N4,
        smoke S1 to S3); 4.0 Governance checks; 5.0 Deviations; 6.0
        Observations; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-03 met; R1 to R7 pass; N1, N3, N4 each fail their tests; smoke S1 to S3 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged"

notes: "Remediation round of change-9d647a8e; one verification audit follows. Batch B1 merges after this round where possible, so B1's session opening uses FR-03."
```

Copyright (c) 2026 William Watson. MIT License.
