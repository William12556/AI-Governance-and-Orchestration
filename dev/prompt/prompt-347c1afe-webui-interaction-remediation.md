Created: 2026 December 12

```yaml
prompt_info:
  id: "prompt-347c1afe"
  task_type: "code_generation"
  source_ref: "change-347c1afe"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-12"
  iteration: 1
  coupled_docs:
    change_ref: "change-347c1afe"
    change_iteration: 1

context:
  purpose: >
    Remediate the verification audit of change-94f50b11: a model picker
    change lost while Send is busy (F-01), a queued Dashboard redraw drawn
    over another screen (F-02), a pointer guard without an end other than
    pointerup (O-07), and three untested front-end wirings (F-03). This is
    the one remediation round of change-94f50b11 (P02.11).
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: dev/audit/audit-94f50b11-verification-2026-12-12.md §3.4, §4.0
    (M14, M15, M17), §6.4, §6.5, §7.0 O-07; then ai/webui/static/busy.js,
    ai/webui/static/chat.js (the modelSel change handler, syncSend,
    renderPickers, markUnavailable, sendClicked), ai/webui/static/app.js
    (select, the screen generation that api.open checks, the api object
    given to a screen), ai/webui/src/plugins/dashboard/screen.js,
    docs/screen.js and items/screen.js (their redraw through
    afterInteraction), tests/webui/test_webui_interaction.py (T7 to T9).
    Facts checked by the planner: a select element cannot go through
    runBusy, because runBusy sets textContent; app.js drops the old
    screen's state handlers on a switch but not a queued afterInteraction
    function.
  knowledge_references:
    - "dev/change/change-347c1afe-webui-interaction-remediation.md (rational.requirements FR-01 to FR-04 are normative)"
    - "dev/issue/issue-347c1afe-webui-interaction-remediation.md"
    - "dev/audit/audit-94f50b11-verification-2026-12-12.md"
    - "dev/prompt/closed/prompt-94f50b11-webui-interaction-reliability.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No server code, design, governance or other document changes beyond the report and the prompt move."
    - "Existing tests: an assertion of T7 to T9 in tests/webui/test_webui_interaction.py may change only where FR-01 to FR-03 change the text it checks (the picker no longer saves through runBusy(send)); keep its intent. Name each changed assertion, its file and line, and its reason in report §2.0. No other existing assertion changes."
    - "Front end: no inline style attribute, no inline script, no external library, no innerHTML; text through textContent."
    - "Docstrings and comments of new or changed code name change-347c1afe and the FR id."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered by the permissions above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "Four requirements, FR-01 to FR-04 as written in change-347c1afe rational.requirements, with the precisions below."
  requirements:
    functional:
      - "FR-01 (F-01) chat.js: state.saving (false, or the key being saved). The modelSel change handler no longer uses runBusy(send, ...): when the key is empty it does nothing; otherwise it sets state.saving, calls syncSend, posts {model} to the settings route, on an error shows 'Model: <message>' and resets state.drawn, reloads the session when it is still the current one, then clears state.saving and calls syncSend (in a finally block). syncSend: Send disabled while a reply runs, the session model is unavailable, or state.saving is set; modelSel disabled while state.saving is set or send.dataset.busy is set. sendClicked calls syncSend before and after its runBusy so the picker is disabled for the send. Send's label and disabled state stay consistent (no enabled 'Send…')."
      - "FR-02 (F-02) app.js: the api object given to a screen gains active(), which returns true while that screen's generation is the current one (the check api.open uses). dashboard/screen.js, docs/screen.js and items/screen.js: the function a redraw passes to afterInteraction returns at once when api.active() is false (with api.active absent, as in older tests, it draws as now)."
      - "FR-03 (O-07) busy.js: PRESS_LIMIT = 10000 ms. release() is also called on a document pointermove or pointerover event whose buttons value is 0 while pressed, on a document contextmenu event, on a document visibilitychange to hidden, and by a timer started at each pointerdown (cleared on release) after PRESS_LIMIT. release() keeps its effect: pressed false, then schedule()."
      - "FR-04 (F-03) tests in tests/webui/test_webui_interaction.py that extract function bodies (balanced braces from 'function <name>' or the handler's opening) and check calls, not only strings: (a) renderPickers' body calls markUnavailable( for an unmatched wanted model and does not select options[0]; (b) the pointerdown listener sets pressed = true; (c) the modelSel change handler posts to the settings route and calls loadSession( after it, and does not call runBusy(send; (d) syncSend's body reads state.saving and sets modelSel.disabled; (e) each of the three screens' queued redraw function checks api.active; (f) busy.js contains the buttons === 0 release, the contextmenu release, the visibilitychange release and PRESS_LIMIT used by a timer in the pointerdown listener; (g) app.js defines active() on the screen api."
    technical:
      language: "JavaScript (ES modules); Python (tests)"
      version: "Python 3.11+; current Safari, Chrome and Firefox"
      standards: ["Existing style of ai/webui/static/ and the plugins"]

design:
  architecture: "No new module; changes inside busy.js, chat.js, app.js and the three screens."
  components: []
  dependencies:
    internal: ["busy.js", "app.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "R1 (FR-04 a, d; FR-01): static structural checks of chat.js", expected: "markUnavailable called in renderPickers; no options[0] selection; syncSend reads state.saving and disables modelSel; the picker handler posts settings, reloads after the save and does not use runBusy(send" }
    - { scenario: "R2 (FR-04 b, f; FR-03): static structural checks of busy.js", expected: "pointerdown sets pressed = true and starts the PRESS_LIMIT timer; releases on pointermove/pointerover with buttons 0, contextmenu and visibilitychange hidden" }
    - { scenario: "R3 (FR-04 e, g; FR-02): static structural checks of app.js and the three screens", expected: "api.active() defined; each queued redraw returns when api.active() is false" }
    - { scenario: "R4: the existing T7 to T9 as permitted", expected: "pass" }
    - { scenario: "R5: full suite", expected: "no failure beyond the baseline" }
  edge_cases:
    - "No Node test runner: behaviour is verified by the browser smoke below."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; R1 to R5 pass; both checkers 0 errors."
    - "Browser smoke (headless Chromium, not committed), the git fixture with the stub planner as in report-94f50b11, 1440x900: (1) audit P1: during a delayed send the picker is disabled; after it, Send is enabled with its label 'Send'; (2) audit P2: a picker change during a delayed save is impossible (picker disabled), the first change is saved; (3) audit P8: Refresh models delayed 4 s on the Dashboard, a workspace change, Documents opened during it: Documents stays after the action ends; (4) a pointerdown dispatched without a pointerup, then a pointermove with buttons 0: a queued redraw is drawn; (5) a pointerdown without any later pointer event: a queued redraw is drawn after about 10 s; (6) a contextmenu event after a pointerdown: a queued redraw is drawn. No console message other than specified 4xx responses. Record each step."
    - "Mutations (not committed), full offline suite, each in its own worktree: (N1) audit M14 (markUnavailable not called): R1 fails. (N2) audit M15 (pointerdown sets nothing): R2 fails. (N3) audit M17 (no reload after the save): R1 fails. (N4) the picker handler back to runBusy(send, ...): R1 fails. (N5) syncSend ignores state.saving: R1 fails. (N6) the Dashboard's active check removed: R3 fails. (N7) the buttons === 0 release removed: R2 fails. (N8) the PRESS_LIMIT timer removed: R2 fails. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-347c1afe-webui-interaction-remediation.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(webui) for code, test(webui) for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/webui/static/chat.js", content: "modified (FR-01)" }
    - { path: "ai/webui/static/busy.js", content: "modified (FR-03)" }
    - { path: "ai/webui/static/app.js", content: "modified (FR-02)" }
    - { path: "ai/webui/src/plugins/dashboard/screen.js", content: "modified (FR-02)" }
    - { path: "ai/webui/src/plugins/docs/screen.js", content: "modified (FR-02)" }
    - { path: "ai/webui/src/plugins/items/screen.js", content: "modified (FR-02)" }
    - { path: "tests/webui/test_webui_interaction.py", content: "added R1 to R3; T7 to T9 changed only as constraints permit" }
    - path: "dev/reports/report-347c1afe-webui-interaction-remediation.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed (with every changed existing assertion,
        its file, line and reason); 3.0 Test results (baseline and final
        counts, R1 to R5, the six smoke steps, N1 to N8); 4.0 Governance
        checks; 5.0 Deviations; 6.0 Observations, including what the
        operator should check live in solax-modbus; 7.0 Session branch,
        starting commit and all commit hashes. Version History row 1.0.
        Complete in one commit: no placeholders.

success_criteria:
  - "FR-01 to FR-04 met; R1 to R5 pass; N1 to N8 each fail their test; the six smoke steps pass"
  - "Full suite: no failures beyond the baseline; existing assertions unchanged except as constraints permit; both checkers 0 errors on dev/"
  - "No picker change is dropped without a request or a message"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "Remediation round of change-94f50b11 (operator decision 2026-12-12; P02.11: at most one). The planner reviews the branch; the operator merges fast-forward only; a verification audit of the remediation follows (P02.10.1); the operator checks live in solax-modbus with the other increment 3 changes before closure."
```

Copyright (c) 2026 William Watson. MIT License.
