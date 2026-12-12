Created: 2026 December 12

```yaml
prompt_info:
  id: "prompt-9796bd57"
  task_type: "code_generation"
  source_ref: "change-9796bd57"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-12"
  iteration: 1
  coupled_docs:
    change_ref: "change-9796bd57"
    change_iteration: 1

context:
  purpose: >
    Web GUI increment 3, change C: proposal actions visible and in view
    (M5), an accurate Git card message (L-09), whole-word file-name slugs
    (L-12), list and details that scroll to their end at every chat height
    (L-13), no summary in the Path cell of proposed rows (L-14), the chat
    head in view at any viewport height (audit-866fc4ca F-01), and the chat
    composer and Dashboard items deferred from change-94f50b11 and
    change-347c1afe. Record M5, L-09 and L-12 in design-7d400678 v1.12
    first.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    before editing: ai/webui/static/app.css (.mact rules, .dhead, .fill and
    .fill.split rules, body.stack aside, the container query),
    ai/webui/static/split.js, ai/webui/src/plugins/docs/screen.js
    (drawRows, drawProposed, proposalTools, groupTools, drawDetails),
    ai/webui/src/plugins/items/screen.js (its fill layout),
    ai/webui/src/plugins/dashboard/screen.js (gitCard, refresh),
    ai/webui/static/chat.js (the modelSel change handler, syncSend,
    renderView, renderPickers, regenerateAction, proposalActions,
    showComposerError), ai/webui/src/services/status.py (git_info),
    ai/webui/src/services/items.py (run_git), ai/webui/src/services/
    writer.py (slug, SLUG_CHARS), tests/webui/test_webui_interaction.py
    (test_r1_chat_js_bodies, _body, _statement), tests/webui/
    test_webui_services.py (the git dict assertion near line 226).
    Facts checked by the planner: '.mact button.b' sets transparent
    background and opacity .75 and only '.msg.prop .mact button.p' restores
    the accent fill; the details area (.fill>.details, .fill.split>.details)
    is the scroll container of a fill screen; '.dhead' is already sticky at
    its top; git_info returns {repository: false, changed: 0, unpushed:
    None} for any failure of 'git rev-parse --is-inside-work-tree' and
    run_git returns None when git cannot run; drawRows puts p.summary in
    the Path cell of proposed rows when the proposal has a title;
    regenerateAction and the chat's Send rejection pass modelKey(), which
    is the unavailable key while state.unavailable is set; the stacked
    chat region's height is max(0px, ...).
  knowledge_references:
    - "dev/change/change-9796bd57-webui-layout-display.md (rational.requirements FR-01 to FR-10 are normative)"
    - "dev/issue/issue-9796bd57-webui-layout-display.md"
    - "dev/reports/report-7d400678-live-check-increment-2.md §5.1 M5, §5.2"
    - "dev/audit/audit-347c1afe-verification-2026-12-12.md §3.4 A4, §4.0 N15, §6.4, §6.5, §7.0 O-05"
    - "dev/audit/audit-94f50b11-verification-2026-12-12.md §3.4 P4, §7.0 O-06, O-09"
    - "dev/audit/closed/audit-866fc4ca-verification-2026-12-09.md §6.5 F-01"
    - "dev/design/design-7d400678-web-gui.md §7.2, §7.3, §7.7"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. Do not change ai/core/, the engine, the checkers, governance documents, the manifest, the templates, READMEs, dev/requirements/ or dev/task.md. In dev/design/ change only design-7d400678, and only with deliverable.design_text."
    - "Existing tests: an assertion may change only where FR-01 to FR-10 change the text or value it checks, keeping its intent: the git dict of a non-repository (FR-03 adds no key there; it should stay unchanged), a static check of app.css, docs/screen.js, dashboard/screen.js or chat.js, an expected slug value (FR-04), and in test_r1_chat_js_bodies the picker statement check (FR-08, replaced by a verbatim check). Name each changed assertion, its file and line, and its reason in report §2.0. No other existing assertion changes."
    - "Security (design §6.0): no new route; git error text is shown through textContent only; no command text from the browser."
    - "Front end: no inline style attribute, no inline script, no external library, no innerHTML; text through textContent."
    - "Docstrings and comments of new or changed code name change-9796bd57 and the FR id; each changed file's header comment names change-9796bd57."
    - "Governance changes are limited to the design text, the report named in deliverable.files and moving this prompt to dev/prompt/closed/."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Ten requirements, FR-01 to FR-10 as written in change-9796bd57 rational.requirements, with the precisions below, and FR-11 (design). Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 (M5 a) app.css: one rule '.mact button.b.p' (accent background, accent-fg colour, accent border, opacity 1) replaces '.msg.prop .mact button.p'; its :disabled state keeps the existing 'button.b:disabled' opacity. No other .mact rule changes."
      - "FR-02 (M5 b, c) docs/screen.js: proposalTools(p) returns its parts so that drawProposed can place the action row (Accept, Edit, Reject) and the rejection reason row inside .dhead after the h2, and the editor, error and result notes in the card; for a running proposal the running notice goes in .dhead instead. revisionPair keeps proposalTools as one block, as now. app.css: '.details .yedit>.mact' is position sticky at bottom 0 with the page background, a top border and padding, above the text areas (z-index below .dhead's). The same rule covers Edit directly (groupTools). The open, drafts and busy behaviour of change-94f50b11 FR-01, FR-03 and FR-09 is unchanged."
      - "FR-03 (L-09) status.git_info: when run_git returns None: {repository: false, changed: 0, unpushed: None, error: 'git could not be run'}. When the return code is not 0: if 'not a git repository' occurs in stderr (case ignored): the current dict without error; otherwise the current dict plus error: the first non-empty stderr line, stripped, at most 200 characters (else 'git failed with exit status <rc>'). When stdout is not 'true': the current dict without error. dashboard/screen.js gitCard: without git.repository, 'Not a git repository' when git.error is absent, else 'Git unavailable: <git.error>'."
      - "FR-04 (L-12) writer.slug: compute text as now; when len(text) > SLUG_CHARS: cut = text[:SLUG_CHARS]; when text[SLUG_CHARS] is '-' keep cut, otherwise when '-' is in cut keep cut up to its last '-', otherwise keep cut; then strip '-'. The empty result still returns kind. Update the docstring."
      - "FR-05 (L-13) Reproduce in headless Chromium: Over/under (body.stack), chat region at its maximum (the context panel at --ctxmin), viewports 1440x900 and 1280x720, Documents and Work items with a selection whose details are longer than the details area, the divider at its default and at both ends. Record the geometry and the cause in report §6.0. Fix with the smallest change in app.css or split.js so that the list and the details each scroll to their last pixel in every case; keep change-ea3a0388 FR-01/FR-02 and change-b93e1a9b FR-13 behaviour. If the defect does not reproduce, record the attempts, make no change for FR-05 and say so in report §5.0."
      - "FR-06 (L-14) docs/screen.js drawRows: the Path cell of a proposed row is cell('—', 'small muted'). The Title cell and the search are unchanged."
      - "FR-07 (866fc4ca F-01) app.css: the lower bound of 'body.stack aside' height is a custom property --chmin (the height of the open chat region's .chead including its border, a fixed px value that the session measures and states in report §2.0) instead of 0px; the --ctxmin bound applies only above it. The collapsed rules are unchanged."
      - "FR-08 (347c1afe F-01, F-02) chat.js modelSel change handler: const hadFocus = document.activeElement === modelSel, read before syncSend; in the finally block after syncSend: if (hadFocus && !modelSel.disabled) modelSel.focus(). tests: in test_r1_chat_js_bodies replace the two operand checks of the picker statement with the verbatim check 'modelSel.disabled = Boolean(state.saving) || Boolean(send.dataset.busy);' and add a check that the handler body contains 'modelSel.focus()' after 'syncSend();' in its finally block."
      - "FR-09 (94f50b11 P4, O-09; 347c1afe O-05) chat.js: regenerateAction's button and the Send rejection button are created disabled with title 'The session's model is unavailable: <reason>' while state.unavailable is set; a view drawn after a usable model is chosen draws them enabled. Send rejection's Enter key does nothing while it is disabled. dashboard/screen.js refresh: the error branch returns before drawing when api.active && !api.active()."
      - "FR-10 (94f50b11 O-06) chat.js: state.modelError holds the session id when the picker handler showed a 'Model: ' error; renderView, when the view is of that session and has no running reply, clears composerErr if its text still starts with 'Model: ' and resets state.modelError. Any action that clears composerErr also resets state.modelError."
      - "FR-11 (design v1.12) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.12 (layout and display)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "No new module. Styles in app.css; Documents placement in docs/screen.js; composer rules in chat.js; git failure text from status.py to the Dashboard; slug rule in writer.py."
  components:
    - name: "status.git_info"
      type: "Python function"
      purpose: "Git counts of the Dashboard and the reason git failed"
      interface:
        inputs: [{ name: "project_root", type: "str | Path", description: "the project root" }]
        outputs: { type: "dict", description: "{repository, changed, unpushed} and, for a failure other than a missing repository, error" }
        raises: []
      logic: ["rev-parse --is-inside-work-tree", "None -> error 'git could not be run'", "rc != 0: 'not a git repository' -> no error; else first stderr line", "status and rev-list as now"]
    - name: "writer.slug"
      type: "Python function"
      purpose: "File-name part of a new document"
      interface:
        inputs: [{ name: "title, kind", type: "Any, str", description: "the proposed title and the document kind" }]
        outputs: { type: "str", description: "lowercase a-z0-9 and hyphens, whole words within SLUG_CHARS, or kind" }
        raises: []
      logic: ["normalise as now", "cut at the last whole word within 40; a first word longer than 40 cut at 40", "strip hyphens; kind when empty"]
    - name: "Documents proposal placement"
      type: "ES module code (docs/screen.js) and CSS"
      purpose: "Proposal actions in the sticky heading; editor actions sticky at the bottom"
      interface:
        inputs: [{ name: "p", type: "proposal", description: "a pending proposal" }]
        outputs: { type: "DOM", description: "heading row and card parts" }
        raises: []
      logic: ["proposalTools parts", "drawProposed: action and reason rows in .dhead", "'.details .yedit>.mact' sticky bottom"]
    - name: "chat composer rules"
      type: "ES module code (chat.js)"
      purpose: "Focus kept, unusable actions disabled, outdated picker error cleared"
      interface:
        inputs: [{ name: "state", type: "chat state", description: "saving, unavailable, modelError, view" }]
        outputs: { type: "DOM state", description: "focus, disabled buttons, composer error" }
        raises: []
      logic: ["hadFocus -> focus after save", "state.unavailable -> Regenerate and Send rejection disabled", "modelError cleared after the reply ends"]
  dependencies:
    internal: ["services.items.run_git", "split.js", "busy.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "C1 (FR-04): writer.slug for '' (kind), a 39-character title, a title whose 41st character is a separator, 'Update the configuration section in the readme file' (cut at a whole word, no 'readm'), a single 50-letter word", expected: "kind; unchanged; the first 40 characters; ends in a whole word, at most 40 characters; the first 40 letters" }
    - { scenario: "C2 (FR-03): git_info on a directory outside git; with run_git patched to return None; with a completed process rc 128 and stderr 'fatal: detected dubious ownership in repository at ...'; on the git fixture", expected: "no error key; error 'git could not be run'; error the first stderr line; repository true as now" }
    - { scenario: "C3 (FR-03): GET /api/dashboard with git_info patched to return an error", expected: "git.error present; other keys unchanged" }
    - { scenario: "C4 (FR-01, FR-02, FR-07): static checks of app.css", expected: "'.mact button.b.p' rule with the accent fill and opacity 1; no '.msg.prop .mact button.p' rule; '.details .yedit>.mact' sticky at bottom 0; 'body.stack aside' height bounded below by var(--chmin)" }
    - { scenario: "C5 (FR-02, FR-06): static checks of docs/screen.js (function bodies, as R1)", expected: "drawProposed appends the action row into the .dhead element; the proposed row's Path cell is '—' and drawRows no longer puts p.summary in it" }
    - { scenario: "C6 (FR-03, FR-09): static checks of dashboard/screen.js", expected: "gitCard shows 'Git unavailable: ' with git.error and 'Not a git repository' without; refresh's error branch checks api.active" }
    - { scenario: "C7 (FR-08 to FR-10): static checks of chat.js (function bodies)", expected: "the picker handler reads document.activeElement before syncSend and calls modelSel.focus() after syncSend in finally; regenerateAction and proposalActions read state.unavailable for disabled; renderView clears a 'Model: ' error through state.modelError" }
    - { scenario: "C8: test_r1_chat_js_bodies as changed by FR-08", expected: "the picker statement checked verbatim" }
    - { scenario: "C9: full suite", expected: "no failure beyond the baseline" }
  edge_cases:
    - "No Node test runner: front-end behaviour is verified by the static checks and the browser smoke below."
    - "A proposal title of only separators: slug returns kind."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; C1 to C9 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), the git fixture with the stub planner as in report-347c1afe, 1440x900 unless stated: (1) a pending proposal of a new document with three parts in Documents: Accept is filled in the accent colour; after scrolling the details to the end, Accept, Edit and Reject are still in view; (2) Edit on that proposal with long text areas: Save and Cancel are in view at the bottom of the details at every scroll position while the editor is in view; Save works; (3) Edit directly on a group: the same; (4) the Path cell of the proposed row reads '—'; (5) FR-05 geometry: the details and the list each scroll to their end (record scrollTop + clientHeight against scrollHeight); (6) Over/under at 1280x250: the chat head with Hide/Chat is in view; (7) keyboard change of the model picker: focus stays on the picker; (8) the session's provider made unusable: Regenerate and Send rejection are disabled with the reason as title; a usable model chosen: both enabled; (9) a picker change during a running reply: the 'Model: ' error shows, and is gone after the reply ends; (10) git_info with an error (patched server, or a fixture without git on PATH): the card reads 'Git unavailable: …'. No console message other than specified 4xx responses. Record each step."
    - "Mutations (not committed), full offline suite, each in its own worktree: (N1) slug cut back to text[:SLUG_CHARS]: C1 fails. (N2) git_info without the 'not a git repository' test (every failure has an error): C2 fails. (N3) git_info without error for other failures: C2 fails. (N4) the '.msg.prop .mact button.p' rule restored in place of FR-01's: C4 fails. (N5) the sticky editor rule removed: C4 fails. (N6) the Path cell shows p.summary again: C5 fails. (N7) the picker focus restore removed: C7 fails. (N8) the picker statement with && instead of ||: C8 fails. (N9) Regenerate not disabled for an unavailable model: C7 fails. (N10) the Dashboard error branch without the active check: C6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-9796bd57-webui-layout-display.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, test(webui) for tests, docs(dev) for the design, report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace 'and 2026-12-11 (v1.10 and v1.11).' with
        'and 2026-12-11 (v1.10 and v1.11) and 2026-12-12 (v1.12).'
    (b) §7.2: after the bullet that begins '- Writes atomically
        (temporary file, then replace)' add the bullet
        '- Names a new document `<prefix>-<uuid>-<slug>.md`; the slug is
        the title in lowercase letters, digits and hyphens, cut after the
        last whole word within 40 characters (a first word longer than 40
        is cut at 40) (v1.12).'
        (one bullet, one line in the file).
    (c) §7.3: after the bullet that begins '- Reject: append a `rejected`
        event' add the bullet
        '- Proposal actions (v1.12): the main action of every action row
        (Accept, Save, Send rejection) is filled in the accent colour. In
        Documents, Accept, Edit and Reject of a proposed new document sit
        in the details heading, which stays in view, and an editor's Save
        and Cancel stay in view at the bottom of the details while the
        editor is open.'
        (one bullet, one line in the file).
    (d) §7.7: after the bullet that begins '- Push; on rejection' add the
        bullet
        '- The Dashboard's Git card says "Not a git repository" only when
        git reports that the project is outside a repository; any other
        failure is shown as "Git unavailable:" with git's first error line
        (v1.12).'
        (one bullet, one line in the file).
    (e) Version History: add after the 1.11 row the row
        '| 1.12 | 2026-12-12 | §7.2 whole-word file-name slug; §7.3 proposal actions filled and kept in view; §7.7 git failure message of the Dashboard (change-9796bd57; operator decisions 2026-12-12) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-11)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-01, FR-02, FR-05, FR-07)" }
    - { path: "ai/webui/static/split.js", content: "modified only if FR-05 needs it" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-08, FR-09, FR-10)" }
    - { path: "ai/webui/src/plugins/docs/screen.js", content: "modified (FR-02, FR-06; FR-05 only if needed)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified only if FR-05 needs it" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js", content: "modified (FR-03, FR-09)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-03)" }
    - { path: "ai/webui/src/services/writer.py", content: "modified (FR-04)" }
    - { path: "tests/webui/", content: "added C1 to C7; test_r1_chat_js_bodies changed as FR-08 requires; other existing assertions unchanged except as constraints permit" }
    - path: "dev/reports/report-9796bd57-webui-layout-display.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason, and the --chmin value); 3.0 Test results
        (baseline and final counts, C1 to C9, the ten smoke steps, N1 to
        N10); 4.0 Governance checks; 5.0 Deviations; 6.0 Observations,
        including the FR-05 geometry and cause and what the operator should
        check live in solax-modbus; 7.0 Session branch, starting commit and
        all commit hashes. Version History row 1.0. Complete in one commit:
        no placeholders.

success_criteria:
  - "FR-01 to FR-11 met (FR-05 met, or recorded as not reproducible as specified); C1 to C9 pass; N1 to N10 each fail their test; the ten smoke steps pass"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Web GUI increment 3, change C (operator decisions 2026-12-12: M5 (a), (b), (c); audit-866fc4ca F-01 included; one triple). The planner reviews the branch; the operator merges fast-forward only; an independent verification audit follows (P02.10.1); the operator checks live in solax-modbus with the other increment 3 changes before closure. Out of scope: M6 and L-15 (change D), audit-81d5b289 F-01 and F-02, L-07, R-01 to R-03."
```

Copyright (c) 2026 William Watson. MIT License.
