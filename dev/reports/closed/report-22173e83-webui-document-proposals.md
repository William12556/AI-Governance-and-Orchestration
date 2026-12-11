# Implementation Report: Document Proposals, Proposal Cards and Document Writes (prompt-22173e83)

Created: 2026 December 7

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-22173e83 with amendment 1 (change-22173e83, issue-22173e83; web GUI work item 2c1) is implemented: FR-01 to FR-09.

- The planner gains one GUI tool, `propose_document` (op `create` or `group`). It validates the proposal and records it in the session. It writes no project file (CON-09). The result is `Proposal p-<8 hex> recorded for the operator's decision.` or `Error: <every problem>` (FR-01).
- `chat/proposals.py` validates against the manifest's `documents:` block, the template's YAML block and the template's Schema section. Required and enum rules are read directly. A key counts as present only when its merged value is not empty. Enum rules apply to merged values, so an enum field left at an empty default is an error (FR-02, amendment 1; see §5.0 item 1).
- Proposal and decision events (`accepted`, `rejected`, `superseded`) are appended to the session. A new pending proposal supersedes earlier pending ones with the same op, uuid, doc and group. The view gives each proposal its current state. Neither event counts as a message. The request sends an accepted or rejected decision as one system line (FR-03).
- `services/writer.py` creates a document from its template at the P00.10 path. It can also revise one group inside an existing document's yaml block, keeping every byte outside the block. It writes the reciprocal references, runs the linter as a subprocess and undoes every write of the accept on an ERROR (FR-04 to FR-06).
- A group revision of a document whose status equals `approval_status.to` sets the status back to `.from`. `approvals.yaml` is never written (FR-07, CON-08).
- `POST /api/proposals/{id}/accept` and `/reject` are added. For a new work item, the writer chooses an unused uuid. The session is then linked to that uuid (a settings event and the index entry), and `open_item` returns the linked session (FR-08).
- The chat shows each proposal as a card. A pending card has Accept, and Reject with an inline reason. A decided card shows its state, the written path, warnings and the reason. A status reset notice and a linter error are shown on the card. No card action is offered while a reply runs (FR-09).

Results: the full suite has no failure (baseline 1196 passed, 4 skipped; final 1211 passed, 4 skipped). T1 to T12 pass. Mutations M1 to M10 each fail their test. Both checkers report 0 errors on `dev/`. Every browser smoke step passed in light and dark. One step found a defect (an empty status line after linking), which was fixed in `4f09146`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change | Functions and contents |
|---|---|---|
| `ai/webui/src/chat/proposals.py` | added (FR-01 to FR-03) | `template_schema`, `template`, `is_empty`, `merge`, `validate`, `active_document`, `active_or_any`, `is_closed`, `record`, `decide`, `decisions`, `find`, `state`, `annotate`, `context_line` |
| `ai/webui/src/services/writer.py` | added (FR-04 to FR-07) | `WriteError`, `apply`, `choose_uuid`, `run_linter`, `findings_on`, `created_line`, `slug`, `footer`, `RECIPROCAL`; create, group revision, reciprocal writes, undo |
| `ai/webui/src/chat/tools.py` | modified (FR-01) | `GUI_TOOL_NAMES` adds `propose_document` (last); `ToolSet(..., record=None)`, `_gui_tools`, `dispatch`, `_propose` |
| `ai/webui/src/chat/runner.py` | modified (FR-03, FR-08) | `view(session_id, fresh=False)` (proposal states, linked sessions), `_build` (linked sessions), `open_item` (linked session first), `_run` (ToolSet record), `_recorder`, `_proposal_id`, `_session_of`, `_pending`, `accept`, `reject` |
| `ai/webui/src/chat/sessions.py` | modified (FR-03, FR-08) | `SETTING_KEYS` adds `uuid`; module docstring (proposal, decision, settings uuid events) |
| `ai/webui/src/chat/context.py` | modified (FR-03) | `to_openai` (decision as a system line), `summary_line` (decision) |
| `ai/webui/src/server.py` | modified (FR-08) | `_add_chat_routes`: `accept_proposal`, `reject_proposal`; `guarded` answers `WriteError` with `{error, findings}` |
| `ai/webui/static/chat.js` | modified (FR-09) | `state.cardNotes`, `yamlLines`, `scalar`, `proposalCard`, `proposalActions`; `renderEvents` renders proposal events; workspace events reload a linked session |
| `ai/webui/static/app.css` | modified (FR-09) | `.msg.prop`, `.prophead`, `.pstate`, `details.propbody`, `.mact[hidden]`, `.rejrow .preason`, primary Accept |
| `tests/webui/test_webui_proposals.py` | added | T1 to T12 |
| `tests/webui/proposal_support.py` | added | fixture project with `ai/engine/` linked in; a valid proposal per kind |
| `tests/webui/test_webui_chat_routes.py` | modified (amendment 1) | line 141, `test_t9_message_reply_with_tool_round`: the sorted names sent to the provider add `"propose_document"` |
| `tests/webui/test_webui_chat_services.py` | modified (amendment 1) | line 289, `test_t8_offered_tools_and_call_time_refusal`: `sorted(ts.names)` adds `"propose_document"` |
| `tests/webui/test_webui_chat_settings.py` | modified (amendment 1) | line 617 (continued on 618), `test_t8_tool_list`: the expected list adds `("propose_document", "gui")` last, the position the implementation gives it |
| `dev/reports/report-22173e83-webui-document-proposals.md` | added | this report |
| `dev/prompt/prompt-22173e83-webui-document-proposals.md` | moved to `dev/prompt/closed/` | — |

No other existing assertion was changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Baseline** (commit `bbe147c`, before any edit): `python3 -m pytest tests/engine tests/webui tests/core -q`: 1196 passed, 4 skipped. Linter: 0 errors, 4 warnings. Protocol checker: 0 errors, 0 warnings.

**Final** (commit `4f09146`): 1211 passed, 4 skipped. No failure.

| Test | Scenario | Result |
|---|---|---|
| T1 `test_t1_valid_and_invalid_proposals` | valid create and group proposals (also group `fields`). Invalid: unknown kind, field, group and group key; generated keys; missing required key; required key at an empty default; placeholder list; enum violation; enum field left empty; group on a missing or closed document; create of an existing kind; two groups; no summary; several problems in one answer. Also: no file written, and no record without a session | pass |
| T1 `test_t1_linter_enums_within_template_schemas` | the linter's `_ENUMS` equal the template Schema enums for every template field they name | pass |
| T2 `test_t2_tool_offer` | `propose_document` offered and last in `GUI_TOOL_NAMES`; MCP `write_file` still filtered; description, enums | pass |
| T3 `test_t3_supersede_and_states` | two pending proposals for the same doc and group, and one for another group: the first is superseded; states in the view; message count 0 | pass |
| T4 `test_t4_create_each_kind` | issue, change, prompt (change source), test, result, audit, prompt (design source): P00.10 path, generated fields, template order, footer, no version_history or metadata for the prompt, no coupled_docs for the design source; the linter gives no ERROR on them | pass |
| T5 `test_t5_group_revision` | revision of `behavior` in a document with text around its yaml block: only that group and version_history changed, bytes outside the block unchanged; `fields` revision keeps id and title | pass |
| T6 `test_t6_reciprocal_references` | change with an issue, result with a test, change whose issue is closed | pass |
| T7 `test_t7_linter_error_undoes_every_write` | linter ERROR (iteration mismatch) on the written change: 422, change removed, the issue's reciprocal write restored, proposal pending | pass |
| T7 `test_t7_other_errors_ignored_and_warnings_recorded` | the fixture's own ERRORs ignored; coupling WARN on the written change returned and recorded in the decision | pass |
| T7 `test_t7_linter_that_cannot_run` | no `ai/engine/`: WriteError 500, nothing written | pass |
| T8 `test_t8_status_reset` | group revision of an approved change: status `proposed`, `status_reset` in the response, `approvals.yaml` unchanged | pass |
| T9 `test_t9_accept_new_work_item_links_session` | uuid null with a used uuid drawn first: `f00df00d` chosen; settings event, index uuid (also rebuilt), `open_item` returns the session without creating `item-f00df00d`, context block names the work item, status in the view | pass |
| T10 `test_t10_reject_and_refusals` | reject with reason: decision, then reply with the rejection message; no or blank reason 400; unknown or malformed id 404; other session 404; no token 403; reject or accept twice 409; while running 409 | pass |
| T11 `test_t11_build_after_proposal_and_decision` | full tool round with the stub provider; tool result kept with its call; accepted decision as one system line; superseded not sent; no project file written | pass |
| T12 `test_t12_front_end_static_checks` | card, Accept, Reject with reason, routes, no action while running, CSS rules, no inline style or script | pass |

**Browser smoke** (headless Chromium, Chrome for Testing 158, Node Playwright 1.63; 1440x900; light and dark; script not committed). Setup:

- A fixture project was built with `proposal_support.project`.
- The fixture held an approved change for `e0e0e0e1` and an issue for `e0e0e0e5` at iteration 2.
- The server was `create_app` with a stub planner. On request text it called `propose_document`; after a tool result it answered with text.

| Step | Light | Dark |
|---|---|---|
| New session; create card for a new work item shows `Proposal: create issue`, `pending`, `new work item`; Accept | pass | pass |
| Card accepted, written path shown, file exists; status line `stage change · next: Planner: write the change document` (after fix `4f09146`; before it the line was empty) | pass | pass |
| Group revision of the approved change; Accept; notice `Status reset: change_info.status approved → proposed; the approval of this stage is stale.` and the coupling WARN | pass | pass |
| Audit proposal; Reject; inline reason; Send rejection; card `rejected` with the reason; the planner's reply follows | pass | pass |
| Change for `e0e0e0e5`; Accept; card shows `Linter: ERROR [coupling] ...: iteration mismatch: own=1, coupled_docs=2`, stays pending with Accept and Reject | pass | pass |
| Console messages | one: `Failed to load resource: ... 422`, logged by Chromium for the specified 422 response (§6.0) | the same |

**Mutations** (not committed; each in its own git worktree; full offline suite):

| Mutation | Failing tests | Result |
|---|---|---|
| M1 enum values not checked | T1 | killed (1 failed) |
| M2 generated keys accepted | T1 | killed (1 failed) |
| M3 no supersede | T3 | killed (1 failed) |
| M4 group revision rewrites the whole file | T4, T5, T7 | killed (3 failed) |
| M5 no undo on ERROR | T7 (two tests) | killed (2 failed) |
| M6 ERRORs on other files block | T1, T3 to T10 (all accept paths over the fixture) | killed (10 failed) |
| M7 no status reset | T8 | killed (1 failed) |
| M8 a used UUID can be chosen | T9 | killed (1 failed) |
| M9 reject starts no reply | T10 | killed (1 failed) |
| M10 empty template defaults count as present | T1 | killed (1 failed) |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same pre-existing warnings) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

**Written document layout** (create):

- The line `Created: 2026 December 7` comes first, then a blank line and one fenced yaml block.
- The block holds the template's top-level keys in template order, dumped with `yaml.safe_dump(sort_keys=False, allow_unicode=True, width=1000)`.
- A blank line follows, then the template's last `Copyright` line.
- Generated values:
  - `id: <prefix>-<uuid>`, `date: 'YYYY-MM-DD'` and `iteration: 1`.
  - `version_history: [{version: '1.0', date, changes: ['Initial <kind> (proposal p-..)']}]` and `metadata` (template values, `schema_type: <kind>`), only when the template has them. T03 has neither.
- `coupled_docs` sets `<kind>_ref` to `<kind>-<uuid>` when a document of that kind exists for the uuid, with its iteration in `<kind>_iteration`; otherwise `''` and `null`. It is omitted for a prompt whose `source_ref` starts with `design-`.
- Path: `ai/workspace/<folder>/<prefix>-<uuid>-<slug>.md`. The slug comes from the title (a-z, 0-9 and hyphens, at most 40 characters); without one it is the kind, so prompts are named `prompt-<uuid>-prompt.md`.

**Reciprocal keys (FR-05)**, set in the same accept unless the other document is closed:

| Created | Other document | Keys set |
|---|---|---|
| change | issue of the uuid | `issue_info.coupled_docs.change_ref: change-<uuid>`, `change_iteration: <change iteration>` |
| result | test of the uuid | `test_info.coupled_docs.result_ref: result-<uuid>` |

The outgoing references the linter's `_COUPLING` checks are filled at create: change → issue (`issue_ref`, `issue_iteration`), prompt → change (`change_ref`, `change_iteration`), test → prompt (`prompt_ref`, `prompt_iteration`) and result → test (`test_ref`, `test_iteration`). T4 runs the real linter over all of them without an ERROR on the written files.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

1. FR-02 enum scope. Enum rules apply to the root fields and to the groups that the Schema requires or the proposal supplies. A group with neither stays at the template's placeholders and is not enum-checked. Under the literal rule, every issue would need `environment.domain` (`domain_1` or `domain_2`), `reproduction.frequency` and `loop_context.failure_mode`. Every result would need `loop_execution.final_state` and `exit_reason`, and every test `verification.sign_off`, even when they do not apply. The root rule is applied literally (for example `change_info.priority` and `audit_info.class` must be given). The one-line change to the literal rule is `checked = [g for g in block if g in spec.groups]` in `proposals.validate`.
2. FR-04 group revision of a mapping group: the supplied keys replace those keys in the document's group, and keys not supplied keep their current values. A non-mapping group (a list or a string) is replaced whole. Rebuilding the group from the template defaults would blank every key the planner did not repeat. For `fields`, generated values (`id`, `date`, `iteration`, `coupled_docs`) are always kept.
3. FR-08: an accept whose proposal is no longer valid in the current workspace answers 422 `{error: 'Proposal no longer valid: <problems>'}` and leaves the proposal pending. The prompt names no status for this case.
4. FR-03: a superseded decision is not sent to the model. It is written during a tool round, between the assistant's call and its tool result, and a system line there would separate the result from its call. The prompt names only the accepted and rejected lines.
5. FR-09: the status reset notice is kept in the browser (per card) until the page reloads. The decision event keeps the field set of design §8.4, and the reset itself remains visible in the document's status and the stage report.
6. FR-08: the accept response also carries `uuid`, `linked` and the session `view`, so the card is redrawn without a second request.
7. Commit `4f09146` (code, found in the smoke) uses `fix(webui)`; the prompt names `feat(webui)` for code. It was left unchanged rather than rewriting history.

No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Operator live check in GTach: oMLX planner proposes an issue for a new work item; Accept; check the file, the linter result, the linked session and its status line.
- Operator live check in GTach: propose and accept a group revision of an approved change; check the status reset notice and the stale approval in the stage report.
- Operator live check in GTach: reject with a reason and see the planner's revised proposal.
- Check live whether the oMLX chat template accepts a system message after the first user message (the decision line). Some templates reject it, and the request would then fail.
- Linking applies to any session without a uuid, the Project session included. A new work item proposed there links the Project session to it.
- A session already linked or an item session is not relinked when it proposes another new work item.
- A create may set a status equal to `approval_status.to` (for example a change created `approved`). FR-07 resets only on revision; approval itself stays in `approvals.yaml` (CON-08).
- Proposal events are not message-action targets: deleting a reply group leaves its proposal card, still pending and acceptable.
- Chromium logs `Failed to load resource ... 422` for the refused accept. This is the specified 422 response, not a script error.
- Written documents keep template placeholders that are not empty by the amendment's rule, for example `src/<component>/<file>.py` in T03 `deliverable.files` and `issue-<uuid>` in T05 `issues_created`.
- `yaml.safe_dump` drops the template's YAML comments; a group revision re-dumps the whole block, so flow style and comments of hand-written documents are normalized.
- `audit_info.class` has no empty enum value, so every audit proposal must give a class, although the template calls it optional.
- The T03 rule target_profile `engine` → `tactical_brief` required is not applied; FR-02 limits the conditional rules to the FR-04 case.
- The validator reads only Schema enums; `test_t1_linter_enums_within_template_schemas` shows the linter's `_ENUMS` add no rule for a template field.
- The linter runs over the whole workspace on every accept (timeout 120 s); its time grows with the workspace.
- The writer creates a missing workspace folder; an undo removes the file but not that folder.
- The linked session's status line was empty after Accept (stale item cache) until fixed in `4f09146`.
- Reciprocal writes add no version_history entry to the other document; they change generated references only.
- `propose_document` declares `uuid` as a string; a model sending `null` or `""` is accepted as a new work item.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

**Branch:** `claude/bold-cannon-ofkfnh` (pushed; not merged, no pull request)

**Starting commit:** `bbe147cb74c2bf874678f20a6639e15a1937789e` (main `bbe147c`, after `dcc5b9f`)

| Commit | Message |
|---|---|
| `f41cc08` | feat(webui): document proposals, proposal cards and document writes (change-22173e83) |
| `2188c66` | test(webui): document proposals T1 to T12 (change-22173e83) |
| `4f09146` | fix(webui): status line of a newly linked session; primary Accept button (change-22173e83) |
| (the commit adding this report) | docs(dev): implementation report for prompt-22173e83; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
