Created: 2026 December 11

```yaml
issue_info:
  id: "issue-94f50b11"
  title: "Web GUI increment 3, change 2: interaction reliability (M4, L-02 to L-06, L-10, L-11)"
  date: "2026-12-11"
  status: "closed"  # change-94f50b11 and remediation change-347c1afe verified; live check 2026-12-16
  severity: "medium"
  type: "defect"
  iteration: 1
  coupled_docs:
    change_ref: "change-94f50b11"
    change_iteration: 1

source:
  origin: "test_result"
  test_ref: "dev/reports/closed/report-7d400678-live-check-increment-2.md §5.1 M4, §5.2 L-02 to L-06, L-10, L-11"
  description: >
    Operator live check of web GUI increment 2 (2026-12-09/10). The findings
    are grouped as change B of increment 3 (operator agreement 2026-12-11).
    The operator called M4 "a real problem".

affected_scope:
  components:
    - { name: "chat front end", file_path: "ai/webui/static/chat.js, ai/webui/static/app.js" }
    - { name: "screens", file_path: "ai/webui/src/plugins/docs/screen.js, items/screen.js, dashboard/screen.js" }
    - { name: "events", file_path: "ai/webui/src/events.py, ai/webui/src/server.py" }
    - { name: "security headers", file_path: "ai/webui/src/security.py" }
    - { name: "status and chat services", file_path: "ai/webui/src/services/status.py, ai/webui/src/chat/runner.py, ai/webui/src/chat/binding.py" }
    - { name: "design", file_path: "dev/design/design-7d400678-web-gui.md" }
  designs:
    - { design_ref: "design-7d400678 v1.10 §3.2, §5.3, §6.0, §8.2" }
  version: "main a4a7dc0 and later; governance 12.17"

reproduction:
  prerequisites: "The web GUI of increment 2 with change-81d5b289, in Safari."
  steps:
    - "M4: click an action button (Approve, Accept, Send) while the workspace or chat files change; the first click often does nothing and nothing shows that a request runs."
    - "L-02: decide on a proposal in Documents while its chat session is open; the chat card keeps showing pending until a reload."
    - "L-03: commit outside the GUI; the Dashboard Git tile stays stale."
    - "L-04: open 'Review open' or 'Proposal pending' on the Dashboard, or click Approve; the chat scrolls to its end instead of showing the card."
    - "L-05: open Documents while a reply of a proposal's session runs, or just after a decision; Accept is clickable and returns 'a reply is running' or an error."
    - "L-06: change the model picker, reload; the choice is gone. With the session's provider unusable (Keychain lookup failed), the picker shows the first usable model and the next message stores it."
    - "L-10: after a Keychain unlock, the model list stays as it was until a browser restart."
    - "L-11: Edit directly with invalid YAML; the error appears and the editor closes with the text lost."
  frequency: "M4 intermittent; the others always"

behavior:
  expected: >
    A click is acted on once and shows at once that its request runs (M4).
    A decision made elsewhere shows in the open chat (L-02). Commits made
    outside the GUI update the Git tile and the work items (L-03).
    Navigation to a review or proposal shows that card (L-04). Proposal
    actions are offered only while they can succeed (L-05). The model
    choice of a session is kept and never replaced without the operator
    (L-06). The model list can be refreshed and responses are not cached
    by the browser (L-10). An edit that fails keeps the editor and its
    text (L-11).
  actual: "See reproduction.steps."
  impact: "Double clicks, stale views and lost input; a silent model switch to a model the operator did not choose."
  workaround: "Reload the page; restart the browser; retype the edit; check the model picker before each message."

analysis:
  root_cause: >
    (M4, inference) Screens and the chat redraw on every state event of the
    one-second poll with replaceChildren, so a button pressed between
    pointerdown and click can be replaced and the click lost; no action sets
    a busy state. (L-02) chat.js reloads the open session only on
    'workspace' events; a decision appends to ai/chat, which refreshes only
    the session list. (L-03) the hub watches ai/workspace, ai/task.md, the
    state folder, ai/config.yaml and ai/chat; git's HEAD, index and refs are
    not watched, and the services cache follows workspace, engine and config
    only (events.GENERATION_AREAS). An approve.py run in a terminal (it
    commits only ai/approvals.yaml) is not seen either. (L-04) renderView
    always ends with scrollEnd(); openPlannerSession takes no target, and
    the Dashboard entries carry no review or proposal id. (L-05) the
    Documents screen shows proposal actions without the reply state of the
    proposal's session. (L-06) the picker choice is sent only with the next
    message (sessions.append stores the model of a user message); and
    renderPickers falls back to the first usable option when the session's
    model is not listed as usable, for example while a Keychain failure is
    remembered (binding.FAILURE_TTL). (L-10) API responses carry no
    Cache-Control header; the server caches the model list for MODELS_TTL
    and a failed provider for FAILURE_TTL, with no way to refresh. (L-11)
    docs/screen.js removes the editor's open key before the request, so the
    redraw after an error rebuilds the area from the current value.
  technical_notes: >
    The session settings route POST /api/chat/sessions/{id}/settings and
    SessionStore.update already record 'model' (SETTING_KEYS). The project
    root may lie inside a larger repository, so the git folder is found
    with git rev-parse at start. Providers.invalidate() exists.

resolution:
  approach: "Requirements FR-01 to FR-09 in change-94f50b11 (operator agreement 2026-12-11, L-06 options (a) and (b))."
  change_ref: "change-94f50b11"

traceability:
  design_refs: ["design-7d400678 v1.10", "requirements-7d400678 v1.0 FR-03, FR-04, FR-05, FR-08, NFR-05"]
  change_refs: ["change-94f50b11"]
  test_refs: ["report-7d400678-live-check-increment-2"]

version_history:
  - version: "1.0"
    date: "2026-12-11"
    changes: ["Initial issue"]
  - version: "1.1"
    date: "2026-12-16"
    changes: ["Status closed: change-94f50b11 merged (93615ed) and verified (audit-94f50b11-verification-2026-12-12), remediated by change-347c1afe (071bc0c, audit-347c1afe-verification-2026-12-12); operator live check passed (report-7d400678-live-check-increment-3). Approver: operator, 2026-12-16"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "issue"
```

Copyright (c) 2026 William Watson. MIT License.
