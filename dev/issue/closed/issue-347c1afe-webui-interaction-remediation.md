Created: 2026 December 12

```yaml
issue_info:
  id: "issue-347c1afe"
  title: "Remediation of change-94f50b11: lost picker change, stale Dashboard redraw, unbounded pointer guard"
  date: "2026-12-12"
  status: "closed"  # change-347c1afe verified (audit-347c1afe); live check 2026-12-16
  severity: "low"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-347c1afe"
    change_iteration: 1

source:
  origin: "code_review"  # verification audit of change-94f50b11
  test_ref: "dev/audit/audit-94f50b11-verification-2026-12-12.md §3.4, §6.4, §6.5, §7.0 O-07"
  description: >
    The verification audit of change-94f50b11 (web GUI increment 3,
    change 2) found F-01 and F-02 (low), F-03 (info) and observation O-07.
    Operator decision 2026-12-12: one remediation round now (P02.11, at
    most one), covering F-01, F-02, F-03 and O-07.

affected_scope:
  components:
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, ai/webui/static/busy.js, ai/webui/static/app.js" }
    - { name: "screens", file_path: "ai/webui/src/plugins/dashboard/screen.js, docs/screen.js, items/screen.js" }
    - { name: "tests", file_path: "tests/webui/test_webui_interaction.py" }
  designs:
    - { design_ref: "design-7d400678 v1.11 §8.2" }
  version: "main 7a9f441"

reproduction:
  prerequisites: "The web GUI at main 7a9f441."
  steps:
    - "F-01: send a message whose request takes a moment and change the model picker during it, or change the picker twice in quick succession; the (second) change is neither saved nor reported and the picker returns to the session's model (audit P1, P2)."
    - "F-02: on the Dashboard, start an action that takes seconds (Refresh models, or Approve in the chat) and open Documents while it runs; when the action ends, the Dashboard is drawn under the Documents nav button (audit P8)."
    - "O-07: a pointer release that never reaches the document (for example swallowed by a native macOS context menu or select popup) leaves interacting() true; every redraw then waits for the next pointer release, including the redraw that ends a reply and re-enables Send."
  frequency: "F-01 and F-02 whenever the timing occurs; O-07 not confirmed in a real browser"

behavior:
  expected: >
    Every picker change is saved or visibly refused. A queued redraw draws
    only while its screen is shown. The pointer guard ends when no button is
    pressed. The front-end wiring of the unavailable model option, the
    pointer guard and the reload after a save is tested.
  actual: "See reproduction.steps; F-03: mutations M14, M15 and M17 of the audit survive the suite."
  impact: "A model choice lost without notice; a wrong screen under the active nav button; a GUI that may appear frozen until the next click."
  workaround: "Choose the model again; select the screen again; click anywhere."

analysis:
  root_cause: >
    (F-01) the picker's change handler saves through runBusy(send, ...);
    while send.dataset.busy is set, runBusy returns at once and no request is
    made; .then(syncSend) then enables Send while its label still reads
    'Send…'. (F-02) the Dashboard queues its redraw with afterInteraction
    and draws into the shared <main> (api.element) without checking that it
    is still the active screen; app.js cannot drop the queued function.
    (O-07) busy.js clears 'pressed' only on pointerup, pointercancel or
    window blur, with no other release condition and no time limit. (F-03)
    T7 to T9 check that strings exist, not that the code is called.
  technical_notes: >
    app.js already keeps a screen generation that api.open checks; the
    queued redraw can use the same check. A select element cannot go
    through runBusy (its textContent would replace the options).

resolution:
  approach: "Requirements FR-01 to FR-04 in change-347c1afe."
  change_ref: "change-347c1afe"

traceability:
  design_refs: ["design-7d400678 v1.11"]
  change_refs: ["change-347c1afe", "change-94f50b11"]
  test_refs: ["audit-94f50b11-verification-2026-12-12"]

version_history:
  - version: "1.0"
    date: "2026-12-12"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status closed: change-347c1afe merged (071bc0c), verified (audit-347c1afe-verification-2026-12-12; F-01, F-02 taken up by change-9796bd57) and passed the operator live check (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
