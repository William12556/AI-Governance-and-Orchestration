Created: 2026 December 12

```yaml
prompt_info:
  id: "prompt-c797fb0f"
  task_type: "code_generation"
  source_ref: "change-c797fb0f"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-12"
  iteration: 1
  coupled_docs:
    change_ref: "change-c797fb0f"
    change_iteration: 1

context:
  purpose: >
    Remediate the verification audit of change-9796bd57: a sticky details
    heading that can cover the whole details area (F-01, likely cause of
    L-13), heading action errors written out of view (F-02), a refused
    model change's error cleared by an unrelated render (F-03), a
    locale-dependent missing-repository test (F-04), a test that accepts
    any --chmin (F-05), and a rejection recorded before its reply fails
    (O-05). This is the one remediation round of change-9796bd57 (P02.11).
    Record F-01 and O-05 in design-7d400678 v1.13 first.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/audit/audit-9796bd57-verification-2026-12-12.md §3.4 (B9,
    B10, B14, B15), §6.3 to §6.5, §7.0 O-05; then ai/webui/static/app.css
    (.dhead, .fill, .fill>.details, .fill.split>.details, the container
    query of change-b93e1a9b FR-13), ai/webui/static/split.js (when the
    split class is set), ai/webui/src/plugins/docs/screen.js
    (proposalTools, drawProposed, revisionPair, resultNote),
    ai/webui/src/plugins/items/screen.js (its .dhead), ai/webui/static/
    chat.js (the modelSel change handler, renderView, act, sendMessage,
    openSession), ai/webui/src/services/status.py (git_info),
    ai/webui/src/services/items.py (run_git), ai/webui/src/chat/runner.py
    (reject, start and how start resolves and validates model and
    profile), tests/webui/test_webui_layout_display.py (C2, C4, C5, C7).
    Facts checked by the planner: .fill is a size container already
    (container-type:size); .fill>.details without split has flex 0 1 auto
    and a content height, so size containment on it would collapse it;
    .fill.split>.details has a flex basis of 0 and a definite height;
    runner.reject calls proposals.decide before self.start.
  knowledge_references:
    - "dev/change/change-c797fb0f-webui-layout-display-remediation.md (rational.requirements FR-01 to FR-06 are normative)"
    - "dev/issue/issue-c797fb0f-webui-layout-display-remediation.md"
    - "dev/audit/audit-9796bd57-verification-2026-12-12.md"
    - "dev/prompt/closed/prompt-9796bd57-webui-layout-display.md"
    - "dev/design/design-7d400678-web-gui.md §7.3"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. In dev/design/ change only design-7d400678, and only with deliverable.design_text. No other governance, template, checker or README change."
    - "Existing tests: an assertion may change only where FR-01 to FR-06 change the text or value it checks, keeping its intent: C4's --chmin check (FR-05), C5's head part check (FR-02), C7's modelError checks (FR-03), C2's run_git patch signature (FR-04), and a test that expects a rejection to be recorded before a model error (FR-06). Name each changed assertion, its file and line, and its reason in report §2.0. No other existing assertion changes."
    - "Security (design §6.0): no new route; the environment addition of run_git is a fixed dict in code, never from the browser."
    - "NFR-05: session files append-only; a refused rejection appends nothing."
    - "Front end: no inline style attribute, no inline script, no external library, no innerHTML; text through textContent."
    - "Docstrings and comments of new or changed code name change-c797fb0f and the FR id; each changed file's header comment or module docstring names change-c797fb0f."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Six requirements, FR-01 to FR-06 as written in change-c797fb0f rational.requirements, with the precisions below, and FR-07 (design). Where this prompt is more specific, it governs."
  requirements:
    functional:
      - "FR-01 (F-01) app.css: '.fill.split>.details' gains 'container:details / size'; a rule '@container details (max-height:159.98px){.dhead{position:static}}' (or the equivalent '(height < 160px)') makes the heading scroll with the content in a split details area lower than 160 px. No container on '.fill>.details' without split. If the session finds a details area with a heading that is not split while details are shown, record it in report §6.0 and leave it. Check that split.js sets the split class whenever the details hold content on Documents and Work items, and record the result."
      - "FR-02 (F-02) docs/screen.js proposalTools: the head part also holds err and ...resultNote(key) after the action and reason rows (for a running proposal: the running notice and resultNote(key)); the body part holds the editor only. revisionPair still appends head and body together, so revision proposals are unchanged. In app.css the heading's error and notes keep their existing classes; no new style unless needed for spacing."
      - "FR-03 (F-03) chat.js modelSel handler: in the catch, set state.modelError = id only when state.view && state.view.reply (a reply ran when the save was refused), and set it there, before the reload; remove 'failed' and the later assignment. renderView keeps its clearing rule (same session, no running reply, text starts with 'Model: '). act, sendMessage and openSession keep resetting state.modelError."
      - "FR-04 (F-04) items.run_git(project_root, *args, env=None): when env is given, the subprocess runs with {**os.environ, **env}; otherwise as now. status.git_info passes env={'LC_ALL': 'C', 'LANGUAGE': 'C'} to its rev-parse call only."
      - "FR-05 (F-05) tests: C4 asserts that --chmin is exactly '52px', with a comment naming the aside's top border (1 px), the divider (6 px) and .chead with its bottom border (44.4 px measured)."
      - "FR-06 (O-05) runner.reject: before proposals.decide, resolve the reply's model and profile from the body and the session exactly as start() does and run the same validation start() runs (factor it into one helper used by both, without changing start's behaviour or messages); on a failure raise the same error (400) and append nothing. The 404 and 409 checks keep their order before it."
      - "FR-07 (design v1.13) Apply deliverable.design_text to dev/design/design-7d400678-web-gui.md exactly, in a separate first commit 'docs(dev): design-7d400678 v1.13 (layout remediation)'."
    technical:
      language: "Python; JavaScript (ES modules); CSS"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/src/, ai/webui/static/ and the plugins"]

design:
  architecture: "No new module. A named size container on the split details area; head and body parts of proposalTools; the picker error rule in chat.js; an environment addition for run_git; one model validation helper shared by start and reject."
  components:
    - name: "details container rule"
      type: "CSS"
      purpose: "Content visible below the heading at every divider position"
      interface:
        inputs: [{ name: "details height", type: "CSS px", description: "the split details area's height" }]
        outputs: { type: "layout", description: ".dhead sticky at 160 px and above, static below" }
        raises: []
      logic: ["container:details / size on .fill.split>.details", "@container details (height < 160px): .dhead position static"]
    - name: "runner model check"
      type: "Python method (chat/runner.py)"
      purpose: "Validate the reply's model and profile before a rejection is recorded"
      interface:
        inputs: [{ name: "session_id, body", type: "str, dict", description: "the session and the request body (model?, profile?)" }]
        outputs: { type: "tuple", description: "the resolved model and profile, as start() uses them" }
        raises: ["the error start() raises for an unusable model or profile (400)"]
      logic: ["resolve as start()", "validate as start()", "reject: check, then decide, then start"]
    - name: "run_git environment"
      type: "Python function (services/items.py)"
      purpose: "Run one git read command with a fixed locale"
      interface:
        inputs: [{ name: "project_root, *args, env", type: "str | Path, str, dict | None", description: "env merged over os.environ when given" }]
        outputs: { type: "CompletedProcess | None", description: "as now" }
        raises: []
      logic: ["env None: as now", "env given: subprocess env {**os.environ, **env}"]
  dependencies:
    internal: ["services.items.run_git", "chat.runner", "chat.proposals", "split.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "D1 (FR-06): POST /api/proposals/{id}/reject with the session's model unusable (stub provider that raises ConfigError), and with a usable model", expected: "400 with start()'s message and no decision event appended (the proposal stays pending; the session file's event count unchanged); usable: 202, decision rejected, a reply started" }
    - { scenario: "D2 (FR-04): git_info with run_git patched to record its arguments; run_git with env on a real command", expected: "the rev-parse call carries env LC_ALL=C and LANGUAGE=C, the status and rev-list calls none; run_git passes the merged environment (a command that prints LC_ALL)" }
    - { scenario: "D3 (FR-01): static checks of app.css", expected: "'.fill.split>.details' declares the details size container; an @container details rule with a 160 px bound sets .dhead position static; '.fill>.details' declares no container" }
    - { scenario: "D4 (FR-02): static checks of docs/screen.js (function bodies)", expected: "proposalTools' head part contains err and resultNote(key); the body part does not" }
    - { scenario: "D5 (FR-03): static checks of chat.js (function bodies)", expected: "the handler's catch sets state.modelError = id only under a state.view.reply condition; no assignment of state.modelError after loadSession in the handler" }
    - { scenario: "D6 (FR-05): C4 as changed", expected: "--chmin equals 52px" }
    - { scenario: "D7: full suite", expected: "no failure beyond the baseline" }
  edge_cases:
    - "No Node test runner: behaviour is verified by the static checks and the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; D1 to D7 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), the harness of audit-9796bd57 (git fixture, stub planner, provider 'ant' raising ConfigError, a proposal with long groups), 1440x900 Over/under: (1) audit B9 repeated (chat 0.6 and 0.85, divider 0.45 to 0.85, a proposal and a document): content visible below the heading at every scroll step where the details area has content; record the smallest visible content height; (2) details area at 200 px: the heading stays sticky; (3) audit B10 repeated: 'Give a reason.' is visible in the heading; a refused Accept's error is visible in the heading; (4) audit B14 repeated: a 400 picker error stays after an unrelated rename of the session; (5) audit B15 repeated: it stays after the release of a held pointer; (6) audit B13 repeated: a 409 error during a reply is cleared when the reply ends; (7) Documents, proposal of a session whose model is 'ant/ant-model': Send rejection shows the 400 error in the heading, the proposal stays pending, no decision recorded; (8) Side by side layout, Documents with a selection: the heading behaves as before (sticky at a details height of 160 px or more). No console message other than specified 4xx responses. Record each step."
    - "Mutations (not committed), full offline suite, each in its own worktree: (P1) the @container rule removed: D3 fails. (P2) the container declared on '.fill>.details' as well: D3 fails. (P3) err moved back to the body part: D4 fails. (P4) state.modelError set for every refusal: D5 fails. (P5) the env argument dropped from git_info's rev-parse call: D2 fails. (P6) run_git ignores env: D2 fails. (P7) reject validates after decide: D1 fails. (P8) --chmin 45px: D6 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-c797fb0f-webui-layout-display-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, test(webui) for tests, docs(dev) for the design, report and prompt move"
  design_text: |
    Edits to dev/design/design-7d400678-web-gui.md, applied exactly:
    (a) Status line: replace 'and 2026-12-12 (v1.12).' with
        'and 2026-12-12 (v1.12 and v1.13).'
    (b) §7.3: in the bullet that begins '- Proposal actions (v1.12):'
        replace 'sit in the details heading, which stays in view, and' with
        'sit in the details heading, which stays in view while the details
        area is at least 160 px high (below that it scrolls with the
        content, v1.13), and'.
    (c) §7.3: at the end of the bullet that begins '- Reject: append a
        `rejected` event' append ' A rejection whose reply cannot start
        (its model or profile is not usable) is refused before it is
        recorded (v1.13).'
    (d) Version History: add after the 1.12 row the row
        '| 1.13 | 2026-12-12 | §7.3 details heading not sticky below 160 px; rejection validated before it is recorded (change-c797fb0f; operator decision 2026-12-12) |'.
  files:
    - { path: "dev/design/design-7d400678-web-gui.md", content: "design_text only (FR-07)" }
    - { path: "ai/webui/static/app.css", content: "modified (FR-01)" }
    - { path: "ai/webui/src/plugins/docs/screen.js", content: "modified (FR-02)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-03)" }
    - { path: "ai/webui/src/services/status.py", content: "modified (FR-04)" }
    - { path: "ai/webui/src/services/items.py", content: "modified (FR-04)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-06)" }
    - { path: "tests/webui/", content: "added D1 to D5; C4 changed (FR-05) and other existing assertions only as constraints permit" }
    - path: "dev/reports/report-c797fb0f-webui-layout-display-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, D1 to D7, the eight smoke steps, P1 to P8); 4.0 Governance
        checks; 5.0 Deviations; 6.0 Observations, including the split.js
        check of FR-01 and what the operator should check live in
        solax-modbus; 7.0 Session branch, starting commit and all commit
        hashes. Version History row 1.0. Complete in one commit: no
        placeholders.

success_criteria:
  - "FR-01 to FR-07 met; D1 to D7 pass; P1 to P8 each fail their test; the eight smoke steps pass"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No rejection is recorded without a reply that can start"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-9796bd57 (operator decision 2026-12-12; P02.11: at most one). The planner reviews the branch; the operator merges fast-forward only; a verification audit of the remediation follows (P02.10.1); the operator checks live in solax-modbus with the other increment 3 changes before closure."
```

Copyright (c) 2026 William Watson. MIT License.
