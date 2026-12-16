Created: 2026 December 12

```yaml
issue_info:
  id: "issue-9796bd57"
  title: "Web GUI layout and display: proposal actions, git message, file-name slug, scroll and chat bounds, composer residues"
  date: "2026-12-12"
  status: "closed"  # change-9796bd57 and remediation change-c797fb0f verified; live check 2026-12-16
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-9796bd57"
    change_iteration: 1

source:
  origin: "user_report"  # operator live check 2026-12-09/10 and verification audits
  test_ref: "dev/reports/report-7d400678-live-check-increment-2.md §5.1 M5, §5.2 L-09, L-12, L-13, L-14; dev/audit/closed/audit-866fc4ca-verification-2026-12-09.md §6.5 F-01; dev/audit/audit-347c1afe-verification-2026-12-12.md §6.4, §6.5, §7.0 O-05; dev/audit/audit-94f50b11-verification-2026-12-12.md §3.4 P4, §7.0 O-06, O-09"
  description: >
    Web GUI increment 3, change C (operator decisions 2026-12-12: M5
    options (a), (b) and (c); audit-866fc4ca F-01 included; one triple).
    Layout and display findings of the increment 2 live check, the info
    finding of audit-866fc4ca, and the chat composer and screen items
    deferred from change-94f50b11 and change-347c1afe (dev/task.md).

affected_scope:
  components:
    - { name: "front end", file_path: "ai/webui/static/app.css, ai/webui/static/chat.js" }
    - { name: "screens", file_path: "ai/webui/src/plugins/docs/screen.js, ai/webui/src/plugins/dashboard/screen.js" }
    - { name: "services", file_path: "ai/webui/src/services/status.py, ai/webui/src/services/writer.py" }
  designs:
    - { design_ref: "design-7d400678 v1.11 §7.2, §7.3, §7.7" }
  version: "main 071bc0c"

reproduction:
  prerequisites: "The web GUI at main 071bc0c."
  steps:
    - "M5: open a pending proposal in Documents. Accept and Save are drawn as faint text without a fill; Save and Cancel sit below the last text area of the editor, out of view for a proposal with several parts; Accept, Edit and Reject scroll out of view with the proposed content."
    - "L-09: make git fail in the project for a reason other than a missing repository (for example git not installed, or 'detected dubious ownership'); the Dashboard Git card reads 'Not a git repository'."
    - "L-12: accept a proposed new document whose title is longer than 40 characters; the file name ends in a cut word ('...-in-the-readm.md')."
    - "L-13: Over/under layout, chat region at its maximum height, a document selected in Documents; the details area cannot be scrolled to its end."
    - "L-14: a pending proposal of a new document in Documents; its Path cell shows the proposal summary."
    - "audit-866fc4ca F-01: Over/under layout, viewport below 306 CSS px; the open chat region is 0 px high and its Hide/Chat control is out of view."
    - "audit-347c1afe F-01: focus the model picker and change it with the keyboard; focus moves to the page body and is not restored."
    - "audit-347c1afe F-02: mutation N15 (the picker's disabled condition with && instead of ||) passes the suite."
    - "audit-347c1afe O-05: Dashboard Refresh fails while another screen is shown; its error is written into the shared screen area."
    - "audit-94f50b11 P4, O-09: the session's model unavailable; Regenerate and Send rejection stay enabled and fail with 400; for Send rejection the rejection is recorded first."
    - "audit-94f50b11 O-06: a picker change refused with 409 while a reply runs; its composer error stays after the reply ends."
  frequency: "Always, under the conditions given"

behavior:
  expected: >
    Proposal actions are visible and stay in view; the Git card names the
    real failure; file names end in whole words; list and details scroll
    to their end at every chat height; the chat control stays in view at
    any viewport height; proposed rows show no summary as a path; the
    composer keeps focus, refuses actions that cannot succeed and clears
    outdated errors.
  actual: "See reproduction.steps."
  impact: "Missed or hard-to-reach decisions, misleading messages, truncated file names, content out of reach, a lost keyboard position."
  workaround: "Scroll, reload, rename the file, change the layout or viewport, click the picker again."

analysis:
  root_cause: >
    (M5) app.css styles '.mact button.b' (message actions) as transparent at
    opacity .75; only '.msg.prop .mact button.p' restores the accent fill,
    so the primary buttons of Documents look like text. The editor's
    actions follow its text areas; the proposed document's action row is
    inside the first card, not in the sticky heading. (L-09) status.git_info
    returns repository false for any failure of 'git rev-parse
    --is-inside-work-tree', including git not running and errors other
    than a missing repository. (L-12) writer.slug cuts at SLUG_CHARS (40)
    characters regardless of word boundaries. (L-13) not established by
    reading; to be reproduced. (L-14) docs/screen.js puts p.summary into
    the Path cell of proposed rows. (866fc4ca F-01) the stacked chat
    region's height is bounded below by 0 (change-866fc4ca FR-01).
    (347c1afe F-01) disabling the focused picker during its save moves
    focus off it; the finally block does not restore it. (F-02) R1 checks
    the operands of the picker statement, not the statement. (O-05) the
    Dashboard refresh error branch has no active check. (P4, O-09)
    Regenerate and Send rejection pass the unavailable key as the model.
    (O-06) the picker's error is cleared only by a later action.
  technical_notes: >
    The details area is the scroll container of the fill layout, so a
    sticky row inside the editor stays at its bottom edge while the editor
    is in view. git reports a missing repository with exit status 128 and
    'not a git repository' in its error output.

resolution:
  approach: "Requirements FR-01 to FR-10 in change-9796bd57; design-7d400678 v1.12."
  change_ref: "change-9796bd57"

traceability:
  design_refs: ["design-7d400678 v1.11"]
  change_refs: ["change-9796bd57", "change-94f50b11", "change-347c1afe", "change-866fc4ca"]
  test_refs: ["report-7d400678-live-check-increment-2", "audit-866fc4ca-verification-2026-12-09", "audit-94f50b11-verification-2026-12-12", "audit-347c1afe-verification-2026-12-12"]

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status closed: change-9796bd57 merged (6088b71) and verified (audit-9796bd57-verification-2026-12-12), remediated by change-c797fb0f (4da1ea0, audit-c797fb0f-verification-2026-12-13); operator live check passed (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
