# Implementation Report: Documents Proposals, Writer Lock and 2c Fixes (prompt-b93e1a9b)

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

prompt-b93e1a9b (change-b93e1a9b, issue-b93e1a9b; web GUI work item 2c2) is **partly implemented and stopped** under the prompt's stop condition. An existing test conflicts with FR-08 and FR-09, and no constraint permits changing it (§5.0).

Done before the stop:

- FR-14: the design-7d400678 v1.8 text was applied exactly, in a separate first commit.
- FR-01: `services/writer.py` holds one process-wide `threading.Lock` (`writer.LOCK`). It is held from an accept's or a direct edit's validation, through the writes and the linter run, to the undo or the success. `apply()` takes the validation as a callable (`validate`). `ChatService.accept` passes its second validation that way, so the validation runs inside the lock. A second accept or edit waits for the lock and is never refused for it.
- FR-02: `GET /api/proposals?state=pending[&uuid=][&path=]` lists the pending proposals of every session, newest first, from the visible events. Each entry has id, session, doc, op, uuid, group, path (the target document of op group), summary, fields, groups, origin and time. The route runs off the loop (`proposals.pending_all`).
- FR-03: `POST /api/proposals/{id}/edit {session, fields?, groups?}` checks that the proposal is pending (404, 409) and validates the edit (400 listing every problem). The edit is recorded as a new proposal with `origin: operator` and the summary `Edited by the operator: <original summary>`. It supersedes the original.
- FR-04: accepting a new-work-item proposal links the session only when the session's kind is `new`. The response adds `linked_session`.
- FR-05: decisions are no longer system messages. Their lines go at the start of the next operator message, as `context.decision_prefixes` sets out.
- FR-06: delete, edit and regenerate supersede the pending proposals recorded in the reply groups they remove, with the reason `Its reply was removed.` (`proposals.supersede_removed`).
- FR-07: regenerate with another model or profile updates the entry and appends a `settings` event with the changed keys. `SETTING_KEYS` gains `model` (and `profile`, §6.0).
- FR-09 (server side): `POST /api/docs/{uuid}/{kind} {path, group, value}` is implemented in `writer.edit_direct`. It parses the YAML (400), validates the edit as a group revision (400 with every problem) and refuses a closed document (409). The write goes through the writer under the lock, with the version entry `Edited directly (operator)`, the status reset, the linter and the undo (422).
- FR-10: `ai/core/src/docs.py` gains `parse(text)` and `NO_BLOCK`, and `documents._parse` calls it. A document without a YAML block is viewed with `notice: "No YAML block: shown as text."`, `error: null` and its `text`.

Not done because of the stop: FR-08, the front end of FR-09 (Documents screen), and FR-11 to FR-13. The new tests T1 to T14 were not written. The browser smoke, the layout matrix and mutations M1 to M9 were not run. The prompt was not moved to `dev/prompt/closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `dev/design/design-7d400678-web-gui.md` | FR-14: design_text (a) to (d), applied exactly |
| `ai/core/src/docs.py` | FR-10: `parse(text)`, `NO_BLOCK` |
| `ai/webui/src/services/documents.py` | FR-10: `_parse` calls `docs.parse`; the view gains `notice` and `text`; `NO_BLOCK_NOTICE` |
| `ai/webui/src/services/writer.py` | FR-01: `LOCK`; `apply(..., validate=, note=)`; `_apply_locked`. FR-09: `EditError`, `parse_value`, `edit_direct`, `DIRECT_NOTE`; `_revise` takes the version note |
| `ai/webui/src/chat/proposals.py` | FR-02: `pending_all`, `origin_of`, `group_of`. FR-03: `record(origin=, supersedes=)`, `edited_summary`. FR-06: `supersede_removed`, `REMOVED_REASON` |
| `ai/webui/src/chat/runner.py` | FR-01: `accept` validates inside the lock. FR-02: `list_proposals`. FR-03: `edit_proposal`, `_from_yaml`. FR-04: link only kind `new`, `linked_session`. FR-06: `delete_event`, `edit` and `regenerate` call `supersede_removed`. FR-07: regenerate records model and profile |
| `ai/webui/src/chat/sessions.py` | FR-07: `SETTING_KEYS` gains `model` and `profile`; docstring |
| `ai/webui/src/chat/context.py` | FR-05: `decision_prefixes`; `to_openai` returns None for decisions; `summary_line` no longer handles decisions; `build` prefixes operator messages |
| `ai/webui/src/server.py` | Routes `GET /api/proposals`, `POST /api/proposals/{id}/edit`, `POST /api/docs/{uuid:[0-9a-f]{8}}/{kind}` (registered before the plugin sub-applications); `EditError` in `guarded` |
| `tests/webui/test_webui_proposals.py` | Existing assertions changed under constraint (a), listed below |

Changed existing assertions (constraint (a): the decision on a proposal was sent as a system message):

- `test_t10_reject_and_refusals`: `{"role": "system", "content": "Proposal <pid> rejected: Use severity high."} in sent` becomes "no system message names the proposal". The assertion `sent[-1] == {"role": "user", ...}` is unchanged. It now also shows that the rejection line is not repeated in reject's own message.
- `test_t11_build_after_proposal_and_decision`: `roles[-5:] == [..., "system"]` and the system content assertion become `roles[-4:] == ["user", "assistant", "tool", "assistant"]` with no decision line in the request. The test then appends an operator message and asserts that the line starts it, followed by a blank line. The tool-call indices shift by one, because there is no trailing system message. `context.to_openai(rejected)` now returns None instead of a system message.

No other existing assertion was changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

Command: `python3 -m pytest tests/engine tests/webui tests/core -q` (Python 3.13.18, Linux).

| Run | Commit | Result |
|---|---|---|
| Baseline | `6142c7e` | 1211 passed, 4 skipped |
| Final | `3868942` | 1211 passed, 4 skipped |

- The suite has no new failure. With the docs screen draft in place, `test_b82_t9_docs_screen` failed, which led to the stop (§5.0). The draft was then set aside, and the final run is without it.
- T1 to T14: not written (stopped).
- Uncommitted backend smoke: a pytest module in the session scratchpad, run once against the fixture project and the real linter, then removed. Results:
  - `GET /api/proposals?state=pending`, with and without `path`: 200; group, path and origin set.
  - `POST /api/proposals/{id}/edit` with `format: yaml`: 200, a new proposal with `origin: operator` and the summary `Edited by the operator: s`. A second edit of the original gives 409 (superseded).
  - `POST /api/docs/{uuid}/change` with a valid value: 200; the group is written, the version entry is `Edited directly (operator)`, and the status is reset from approved to proposed. YAML that does not parse gives 400 with `field: value`. A request without the token gives 403.
  - Accepting a new-work-item proposal from the project session: 200, with `linked: null` and `linked_session: null`.
- Browser smoke and layout matrix: not run (stopped).
- Mutations M1 to M9: not run (stopped).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same: three `metadata.schema_type is missing` and one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The final checks were run before this report was added. The report has no YAML block.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

1. **Stop: a conflict with an existing test.** `tests/webui/test_webui_screens.py::test_b82_t9_docs_screen` (change-b82c3087 FR-05) asserts `"api.post" not in text` for `ai/webui/src/plugins/docs/screen.js`; its docstring describes the Documents screen as reading only. FR-08 (Accept, Edit, Reject in the Documents screen) and FR-09 (Ask planner to revise, Edit directly) require the screen to post. Constraint (a), (b) or (c) does not cover this assertion, and "No other existing assertion changes" applies. The prompt's stop condition was therefore applied: recorded here and in §6.0, and the implementation stopped. Keeping the assertion true by hiding the calls was not done; for example, `const { post } = api` or moving the posts into `app.js` would keep the assertion's text and break its intent. Proposed resolution for the planner: amend the prompt to permit changing that single assertion (for example, to assert that the screen posts only to `/api/proposals/` and `/api/docs/{uuid}/{kind}` and the chat messages route), then let a session complete FR-08, the front end of FR-09, FR-11 to FR-13 and the tests.
2. Because of the stop, the following were not done: FR-08; the front end of FR-09; FR-11, FR-12 and FR-13 (`docs/screen.js`, `items/screen.js`, `app.css`); T1 to T14; the browser smoke and layout matrix; M1 to M9; and the move of the prompt to `dev/prompt/closed/`. The issue and change documents are left active, as specified.
3. Commit `6759502` alone fails `test_t10_reject_and_refusals` and `test_t11_build_after_proposal_and_decision`. The commit types required by the prompt (`feat(webui)`, then `test(webui)`) split the code from the permitted assertion changes. `3868942` restores a passing suite.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Stop: `test_b82_t9_docs_screen` asserts `"api.post" not in` the Documents screen, which conflicts with FR-08 and FR-09; the constraints have no permission for it (§5.0 item 1).
- A draft of `docs/screen.js` was written before the conflict surfaced. It covers FR-08, the front end of FR-09, FR-10, FR-11 (view request token and path check) and the FR-12 row centring. It is not committed, and it exists only in this session's scratchpad (`docs-screen-draft.js`), which is not durable.
- FR-11 for Work items: `items/screen.js` makes no per-row view request; its details are drawn from the list response. The only late-response case is two overlapping `/api/items/` list fetches. A list request token would cover it. The planner may wish to state this in the amended prompt.
- FR-03 route: the Documents screen has no YAML parser (no external library). `POST /api/proposals/{id}/edit` therefore also accepts `format: "yaml"`, with `fields` and each `groups` value as YAML text, and parses them on the server (400 naming the part). Without `format`, the body takes objects as FR-03 states.
- FR-03: an edit of an edited proposal keeps one `Edited by the operator: ` prefix, not two (`proposals.edited_summary`).
- FR-07: `SETTING_KEYS` gains `profile` as well as `model`, so that `update()` records a changed profile in the same settings event. `rebuild_index` already applied any settings key, so no rebuild change was needed.
- FR-09: a direct edit is validated and written as a group revision, so a mapping group is merged key by key (`{**existing, **value}`, as for proposals). Removing a key in the text area does not remove it from the document. The operator should know this, or the planner may decide that a direct edit replaces the group.
- FR-09: for `group: fields`, the value may hold only non-generated root fields (the validator refuses generated ones), so the screen's text area must leave out generated fields.
- FR-09: a closed document gives 409. A path that is not the work item's listed document of that kind gives 404. The open document of another path of the same kind and uuid gives 409.
- FR-05: a decision after the last operator message whose time is before that message's time is appended after the message's other decision lines. This occurs only when stored times are out of order.
- FR-01: `writer.apply` keeps its positional signature; `proposal` is ignored when `validate` is given. A RequestError or EditError raised by `validate` propagates out of the lock unchanged.
- `POST /api/docs/{uuid}/{kind}` is registered in `_add_chat_routes`, which runs before the plugin sub-applications are added, so it is matched before the docs plugin's `/api/docs/` routes. The uuid is restricted to 8 hex characters in the route pattern.
- Operator live check in GTach, once the work item is complete: proposals in Documents, edit and accept, Ask planner to revise, Edit directly with a linter ERROR and a status reset, and the layout points in a short window. Before then, it is worth checking the FR-05 decision lines live (the next operator message starts with them) and that the project session is no longer linked on an accept.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Session branch: `claude/happy-tesla-jkwk0z`. Starting commit: `6142c7e` (main at the start; at or after `0891df6`, as required).

| Commit | Message |
|---|---|
| `6978f07` | docs(dev): design-7d400678 v1.8 (proposal decisions) |
| `6759502` | feat(webui): writer lock, proposal listing and edit, direct edits, decision lines (change-b93e1a9b) |
| `3868942` | test(webui): decision lines in the next operator message (change-b93e1a9b FR-05) |
| (the commit adding this report) | docs(dev): report for prompt-b93e1a9b (stopped at a test conflict) |

The branch is pushed and not merged. No pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report (implementation stopped under the prompt's stop condition) |

---

Copyright (c) 2026 William Watson. MIT License.
