Created: 2026 December 12

```yaml
issue_info:
  id: "issue-c797fb0f"
  title: "Remediation of change-9796bd57: sticky heading covers the details, heading errors out of view, picker error cleared early, git locale, rejection recorded before a failing reply"
  date: "2026-12-12"
  status: "closed"  # change-c797fb0f verified (audit-c797fb0f); live check 2026-12-16
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-c797fb0f"
    change_iteration: 1

source:
  origin: "code_review"  # verification audit of change-9796bd57
  test_ref: "dev/audit/audit-9796bd57-verification-2026-12-12.md §3.4 B9, B10, B14, B15, §6.3, §6.4, §6.5, §7.0 O-05"
  description: >
    The verification audit of change-9796bd57 (web GUI increment 3,
    change C) found F-01 (medium), F-02 and F-03 (low), F-04 and F-05
    (info) and observation O-05. Operator decision 2026-12-12: one
    remediation round now (P02.11, at most one) covering F-01 to F-05 and
    O-05; F-01 remedied by a heading that stops being sticky in a low
    details area.

affected_scope:
  components:
    - { name: "styles", file_path: "ai/webui/static/app.css" }
    - { name: "Documents", file_path: "ai/webui/src/plugins/docs/screen.js" }
    - { name: "chat front end", file_path: "ai/webui/static/chat.js" }
    - { name: "services", file_path: "ai/webui/src/services/status.py, ai/webui/src/services/items.py" }
    - { name: "chat service", file_path: "ai/webui/src/chat/runner.py" }
    - { name: "tests", file_path: "tests/webui/" }
  designs:
    - { design_ref: "design-7d400678 v1.12 §7.3" }
  version: "main 51ba004"

reproduction:
  prerequisites: "The web GUI at main 51ba004."
  steps:
    - "F-01: Over/under, chat at its maximum (or 0.6 with the divider towards the list), a proposal or document selected; the sticky details heading fills the details area and scrolling shows no content (audit B9; likely cause of L-13)."
    - "F-02: a proposal's details scrolled down; Send rejection with an empty reason, or a refused Accept; the message is written into the card, out of view (audit B10)."
    - "F-03: a model change refused (400) with no reply running; the 'Model: ' error disappears at the next unrelated render, or at once when a held pointer deferred the reload's render (audit B14, B15)."
    - "F-04: with git's messages translated (for example LANGUAGE=de), a project outside a repository shows 'Git unavailable: <translated message>'."
    - "F-05: mutation N19 (--chmin:45px) passes the suite."
    - "O-05: Documents, a proposal whose session's model is unusable; Send rejection records the rejection, then the planner's reply fails with 400."
  frequency: "F-01 at reachable divider positions; the others whenever the condition occurs"

behavior:
  expected: >
    Content is visible below the heading at every divider position; a
    heading action's error shows where the action is; a refused model
    change keeps its error until the operator acts, unless it was refused
    because a reply ran and that reply has ended; the missing-repository
    test does not depend on git's language; a rejection whose reply cannot
    start is refused before it is recorded.
  actual: "See reproduction.steps."
  impact: "Details unreadable at some divider positions; a decision that seems ignored; a refusal reason lost; a misleading git message; a rejection recorded without its reply."
  workaround: "Move the divider; scroll to the top; repeat the change; choose a usable model first."

analysis:
  root_cause: >
    (F-01) .dhead is sticky at any details height; FR-02 of change-9796bd57
    raised the proposal heading from 34 to 64 px. (F-02) proposalTools
    keeps err and the result notes in the body part. (F-03) the picker
    handler sets state.modelError for every refusal; renderView clears at
    the next render without a reply. (F-04) git_info matches git's English
    message; run_git sets no locale. (F-05) C4 checks only a positive
    --chmin. (O-05) runner.reject appends the rejected decision before
    start() validates the model.
  technical_notes: >
    In split mode the details area has a definite height (flex basis from
    --split), so it can be a size container; without split its height
    follows its content and size containment would collapse it.

resolution:
  approach: "Requirements FR-01 to FR-06 in change-c797fb0f; design-7d400678 v1.13."
  change_ref: "change-c797fb0f"

traceability:
  design_refs: ["design-7d400678 v1.12"]
  change_refs: ["change-c797fb0f", "change-9796bd57"]
  test_refs: ["audit-9796bd57-verification-2026-12-12"]

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status closed: change-c797fb0f merged (4da1ea0), verified (audit-c797fb0f-verification-2026-12-13) and passed the operator live check (report-7d400678-live-check-increment-3; F-01 accepted at C14). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
