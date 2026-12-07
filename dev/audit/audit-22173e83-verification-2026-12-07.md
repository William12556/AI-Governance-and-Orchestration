# Verification Audit — Document Proposals, Proposal Cards and Document Writes (change-22173e83)

Created: 2026 December 7

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-22173e83 (web GUI work item 2c1). The claims audited are issue-22173e83 v1.0, change-22173e83 v1.0, prompt-22173e83 (closed, with amendment 1) and report-22173e83 v1.0.
  - Commits: `f41cc08` (feat(webui)), `2188c66` (test(webui)) and `4f09146` (fix(webui)). The report and the prompt move are in `e7b0d55`.
  - Range requested: `bbe147c..e7b0d55`. `bbe147c` is the planner's amendment 1 commit and the starting commit named in report §7.0.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-09 are implemented. The 15 added test functions (T1 to T12) are present and pass (§3.0).
  - **Deviations:** report §5.0 records seven. Two narrow the literal text of an FR: enum rules are not applied to an optional group the proposal does not supply (FR-02), and a group revision merges the supplied keys into the existing group instead of replacing it (FR-04). Neither causes a linter ERROR or a loss of data; both are for the planner to confirm (§6.5).
  - **CON-08, CON-09, NFR-05:** `approvals.yaml` is never named in a write; the tool writes only session events; every project file write goes through `write_atomic`, and the undo restores bytes through `write_atomic` or removes a created file (§3.3).
  - **Off the loop:** with the linter blocking 1 s, the largest event-loop gap was 0.019 s on accept and 0.051 s on reject (§3.4).
  - **Mutations:** M1 to M10 were re-run against the full offline suite. Each was killed (§4.0).
  - **Suite:** `bbe147c` 1196 passed, 4 skipped; `e7b0d55` 1211 passed, 4 skipped. Both checkers report 0 errors at both commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files` and the prompt move. The three changed tool-set assertions are the three amendment 1 permits (§5.2).
  - **Browser check:** 12 steps in headless Chromium, light and dark. All pass. The only console line is Chromium's resource error for the specified 422 response (§3.5).
  - **Findings:** one low finding, F-01. Accepts are not serialized across sessions. When an accept is undone after a linter ERROR, its undo restores the earlier bytes of a document that another session's accept revised in the meantime. That accept is recorded as `accepted`, but its revision is lost (§6.4).
- **Recommendation:** no unmet acceptance criterion, no regression and no introduced defect of medium severity or higher. change-22173e83 can close after the operator's live check in GTach and the planner's confirmation of the two FR deviations. F-01 is recorded in the task register as deferred (P02.11) (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/cool-cori-7ghk2o` was at `e7b0d55` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-fba779c0 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `e7b0d55` (the checkout) and in a detached worktree at `bbe147c`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Code review:** `git diff bbe147c e7b0d55` was read line by line against FR-01 to FR-09, together with the call sites it depends on:
  - `manifest._template_block`, `DocumentSpec` and the stage `evidence` of the manifest;
  - `documents.list_documents` and `documents._parse`;
  - `SessionStore.append`, `update`, `visible` and `_lock` (an `RLock`);
  - `ChatService._act`, `_check_idle`, `reply_group`, `_actionable` and `start`;
  - `context._paired`;
  - `chat.js` `el`, `act`, `showView` and `renderEvents`.
- **Mutations:** each of M1 to M10 was applied by script to its own detached worktree at `e7b0d55`, and the full offline suite was run on each, four worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in the session scratchpad, not committed). All of them exercise lines the change altered:
  - P1: event-loop lag on accept and reject, with `writer.run_linter` blocking 1 s before the real linter runs.
  - P2: two sessions of one work item. Session A accepts a change that the linter refuses (the T7 iteration mismatch). Its reciprocal write touches the issue. While A's linter runs (1 s delay), session B accepts a revision of that issue's `behavior` group.
  - P3: an issue whose `source.description` holds the line `` ``` ``.
  - P4: two sessions accept revisions of different groups of one change at the same time.
  - P5: a proposal made in a reply group, then that group deleted through the 2b2b delete route, then the proposal accepted.
  - P6: the path form of the linter's finding lines, against which `findings_on` matches.
- **Browser check:** headless Chromium 158.0.8127.88 (Playwright 1.63.0, driven from Node; the server ran in a separate Python process), 1440 × 900, light and dark (`colorScheme`).
  - The server came from `server.create_app` on `proposal_support.project`. The fixture added an approved change for `e0e0e0e1` and an issue for `e0e0e0e5` at iteration 2.
  - A stub planner called `propose_document` based on the request text and answered in text after a tool result. Its reply to a rejection waited 3 s.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `e7b0d55` | Result |
|---|---|---|---|
| FR-01 | GUI tool `propose_document` (op, doc, uuid, fields, groups, summary). The description says it records a proposal and writes nothing. The result is `Proposal p-<8 hex> recorded …` or `Error:` followed by every problem | `tools.py` `GUI_TOOL_NAMES` (last), `_gui_tools`, `dispatch`, `_propose`; `ToolSet(record=…)`; `runner._recorder`. T1, T2, T11 | Met |
| FR-02 | Validation against the manifest, the template and the Schema: kind, op and uuid rules, closed documents, generated keys, known names and keys, required keys on merged non-empty values, enums on merged values, the T03 if/then rule | `proposals.validate`, `is_empty`, `merge`, `_enum_problems`, `_root_enums`, `template_schema`, `is_closed`, `active_document`. T1 (15 invalid cases and one combined case listing every problem), M1, M2, M10. Report §5.0 item 1: enums are not checked in a group the Schema does not require and the proposal does not supply | Met, with a deviation (§6.5) |
| FR-03 | Proposal and decision events; supersede earlier pending proposals of the same uuid, doc and group; state in the view; not counted; `build` sends the stored tool result, and sends an accepted or rejected decision as one system line | `proposals.record` (under the store's `RLock`), `decide`, `annotate`, `context_line`; `context.to_openai`, `summary_line`; `runner.view`. T3, T11, M3. A superseded decision is not sent (report §5.0 item 4) | Met |
| FR-04 | Writer: P00.10 path and slug; `Created:` line, one yaml block, the template footer; template order, defaults and merges; generated fields; `coupled_docs`; version_history and metadata only when the template has them; no `coupled_docs` for a design-source prompt; a group revision keeps every byte outside the block and adds a version_history entry; `safe_dump` options | `writer._create`, `_revise`, `_revise_text`, `_yaml_span`, `slug`, `footer`, `created_line`, `dump`. T4 (seven documents, real linter), T5, M4. Report §5.0 item 2: a mapping group revision merges keys instead of replacing the group | Met, with a deviation (§6.5) |
| FR-05 | Reciprocal keys: the issue's `change_ref` and `change_iteration` on a change create, and the test's `result_ref` on a result create; a closed document is left unchanged | `writer.RECIPROCAL`, `_reciprocal` (`active_document`). T6 | Met |
| FR-06 | The linter runs as a subprocess from the project root, in a thread, with a 120 s timeout. An ERROR on a written file undoes every write and answers 422 `{error, findings}`, and the proposal stays pending. A WARN is recorded. Findings on other files are ignored. A linter that cannot run answers 500 and undoes | `writer.run_linter`, `findings_on`, `apply` (`except BaseException: _undo`), `_undo`; `server.guarded` (`WriteError`). T7 (three tests), M5, M6, P6 (paths are project-relative) | Met |
| FR-07 | A group revision of a document whose status equals `approval_to` sets it to `approval_from`; the response says so; `approvals.yaml` untouched | `writer._status_path`, `_revise` (`reset`); `status_reset` in the response; card notice. T8, M7. Browser check | Met |
| FR-08 | Accept and reject routes with 404, 409 and 400. Accept validates again, writes and appends the decision. A null uuid chooses an unused uuid and links the session (settings event, index entry), and `open_item` returns that session. Reject appends the decision and starts a reply with the rejection message (202) | `runner.accept`, `reject`, `_pending`, `_session_of`, `_proposal_id`, `open_item`, `view(fresh)`, `_build`; `sessions.SETTING_KEYS` (`uuid`); `writer.choose_uuid`; `server.accept_proposal`, `reject_proposal`. T9, T10, M8, M9. Report §5.0 items 3 and 6 add a 422 for a proposal that is no longer valid and extra response keys | Met |
| FR-09 | Proposal card with kind, op, uuid or `new work item`, summary, a collapsible list and its state; Accept, and Reject with an inline reason; written path, warnings, status reset notice, linter error kept pending; decided cards show their state and reason; no action while a reply runs | `chat.js` `proposalCard`, `proposalActions`, `yamlLines`, `scalar`, `renderEvents`, `state.cardNotes`; all text through `textContent`; `app.css` `.msg.prop`, `.pstate`, `.preason`, `.mact[hidden]`. T12. Browser check | Met |

### 3.2 Written Document Layout

- **T4** writes one document of each kind (an issue, a change, a prompt with a change source, a test, a result and an audit) and a prompt with a design source. The real linter reports no ERROR on any of them.
  - The first line is `Created: …`, then a blank line and the yaml block.
  - The template's top-level keys appear in template order.
  - The last line is the template's last `Copyright` line, preceded by a blank line.
  - Each document has `id`, `date` and `iteration` filled.
  - The change-source prompt has `coupled_docs` `{change_ref: change-<uuid>, change_iteration: 1}`, and neither version_history nor metadata. The design-source prompt has no `coupled_docs`.
- **T5** inserts text before and after the yaml block and then revises `behavior`. The text before and after the block is byte-identical. Only `behavior` and version_history change, and version 1.0 becomes 1.1.
- **Browser check:** the accepted issue was written as `ai/workspace/issues/issue-<uuid>-export-fails.md`. The revised change had `status: proposed` and the new scope summary.

### 3.3 CON-08, CON-09, NFR-05, NFR-02

- **CON-08:** `writer.py` and `proposals.py` name `approvals.yaml` only in a docstring. T8 compares the bytes of `ai/approvals.yaml` before and after a status reset.
- **CON-09:** `propose_document` calls `proposals.validate` and `record`. These read the workspace and append session events only. T1 and T11 compare snapshots of `ai/workspace/` and `approvals.yaml` before and after the tool calls. No other tool was added (T2; the three amended assertions).
- **NFR-05:**
  - Session writes are `store.append` calls: proposal and decision events, and the `uuid` settings event through `update`.
  - Project file writes are `write_atomic` in `apply` and `_undo`. The only other file operations are `unlink` in `_undo` for a created file and `mkdir` of a missing workspace folder.
  - T7 shows that the snapshot after a 422 equals the snapshot before: the created change is removed and the issue is restored.
- **NFR-02:** the added code contains no `log` call. Responses carry linter finding lines about workspace documents and the session view; neither holds a key value. The one `subprocess` call is the specified linter run.

### 3.4 Blocking Work off the Event Loop

| Route (P1, linter blocking 1 s) | Status | Largest loop gap |
|---|---|---|
| `POST /api/proposals/{id}/accept` | 200 | 0.019 s |
| `POST /api/proposals/{id}/reject` (including the reply start) | 202 | 0.051 s |

- `accept` and the decision of `reject` run through `_act`, in `asyncio.to_thread`. Validation, the writes, the linter subprocess and the fresh status scan all run in that thread.
- `propose_document` runs `_propose` in `asyncio.to_thread` from `dispatch`.
- `_act` adds the session to `_acting`, so a message, a regenerate or a second action on the same session answers 409 meanwhile (T10). It does not serialize actions across sessions; see F-01.

### 3.5 Browser Check (FR-07, FR-08, FR-09)

| Step | Light | Dark |
|---|---|---|
| New session; `Please draft a new issue`: card `Proposal: create issue`, `pending`, `new work item`, Accept and Reject | pass | pass |
| The `Proposed fields and groups` list opens and shows `title: Export fails` | pass | pass |
| Accept: card `accepted` and `Written: ai/workspace/issues/issue-<uuid>-export-fails.md`; the file exists | pass | pass |
| The status line of the linked session reads `· stage change · next: Planner: write the change document` | pass | pass |
| Group revision of the approved change; Accept: card `accepted` and notice `Status reset: change_info.status approved → proposed; the approval of this stage is stale.` | pass | pass |
| The change file holds `status: proposed` and the revised scope | pass | pass |
| Audit proposal; Reject; Send rejection with an empty reason: `Give a reason.` shown on the card | pass | pass |
| While the rejection reply ran (3 s): no action button visible in the chat | pass | pass |
| Card `rejected` with `Reason: Use class ad_hoc.`; the planner's reply follows | pass | pass |
| Change proposal for `e0e0e0e5`; Accept: card shows `Linter: ERROR [coupling] …: iteration mismatch: own=1, coupled_docs=2`, stays `pending` with Accept | pass | pass |
| No change file for `e0e0e0e5` exists after the refused accept | pass | pass |
| Console | one line: `Failed to load resource: … 422` | the same |

- No other pending card existed during the reply step. The step therefore shows the message action rows hidden. The card rule (`st === 'pending' && !running`) is covered by T12.
- The console line is Chromium's report of the specified 422 response, as report §3.0 records. It is not a script error.

### 3.6 Test Cases

| Test | Test function | Result |
|---|---|---|
| T1 | `test_t1_valid_and_invalid_proposals`, `test_t1_linter_enums_within_template_schemas` | Present, pass |
| T2 | `test_t2_tool_offer` | Present, pass |
| T3 | `test_t3_supersede_and_states` | Present, pass |
| T4 | `test_t4_create_each_kind` | Present, pass |
| T5 | `test_t5_group_revision` | Present, pass |
| T6 | `test_t6_reciprocal_references` | Present, pass |
| T7 | `test_t7_linter_error_undoes_every_write`, `test_t7_other_errors_ignored_and_warnings_recorded`, `test_t7_linter_that_cannot_run` | Present, pass |
| T8 | `test_t8_status_reset` | Present, pass |
| T9 | `test_t9_accept_new_work_item_links_session` | Present, pass |
| T10 | `test_t10_reject_and_refusals` | Present, pass |
| T11 | `test_t11_build_after_proposal_and_decision` | Present, pass |
| T12 | `test_t12_front_end_static_checks` | Present, pass |

- The 15 functions are all in the new file `tests/webui/test_webui_proposals.py`, with helpers in the new `tests/webui/proposal_support.py`. This matches 1211 − 1196.
- Each test covers its prompt scenario. T1 adds a placeholder list, two groups in one revision, a missing summary and a check that every problem is listed in one answer. T7 adds the linter that cannot run. T9 makes the first drawn uuid a used one.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `e7b0d55`. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | `_enum_problems`: the enum condition → `if False:` | 1 failed, 1210 passed | T1 | same |
| M2 | `field_problems`: a generated key → `pass`; `group_problems`: a generated group → `return []` | 1 failed, 1210 passed | T1 | same |
| M3 | `record`: `for old in earlier:` → `for old in []:` | 1 failed, 1210 passed | T3 | same |
| M4 | `_revise_text`: `return dump(data)` (the whole file replaced by the block) | 5 failed, 1206 passed | T4, T5, T6, T7 (undo), T8 | T4, T5, T7 |
| M5 | `apply`: `except BaseException: pass` (no undo) | 2 failed, 1209 passed | T7 (undo, cannot run) | same |
| M6 | `apply`: `mine = run_linter(...)` (findings on every file) | 10 failed, 1201 passed | T1, T3 to T10 | same |
| M7 | `_revise`: the status reset condition → `if False:` | 1 failed, 1210 passed | T8 | same |
| M8 | `choose_uuid`: `if True:` (first candidate taken) | 1 failed, 1210 passed | T9 | same |
| M9 | `reject`: `return "00000000"` instead of `start(...)` | 1 failed, 1210 passed | T10 | same |
| M10 | `is_empty`: only `None` is empty | 1 failed, 1210 passed | T1 | same |

- All ten mutations are killed by their named tests. No mutation survives.
- The mutated lines were chosen here; report §3.0 does not record its exact edits. M4 kills two more tests here than in the report. `_revise_text` also writes the reciprocal references, so T6 and T8 fail as well. This does not affect the result.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `bbe147c` (baseline) | 1196 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `e7b0d55` (after) | 1211 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.0 and §4.0.
- The four linter warnings are the baseline's.
- The 15 additional passes are the 15 added functions. `ai/core/`, the engine, `approve.py` and the checkers are unchanged.
- The existing tests of `open_item`, `view`, `_build`, `to_openai`, `update`, `rebuild_index` and the 2b2b actions pass unchanged.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `f41cc08` feat(webui) | `ai/webui/src/chat/context.py`, `proposals.py` (new), `runner.py`, `sessions.py`, `tools.py`, `ai/webui/src/server.py`, `ai/webui/src/services/writer.py` (new), `ai/webui/static/app.css`, `chat.js` |
| `2188c66` test(webui) | `tests/webui/test_webui_proposals.py` (new), `proposal_support.py` (new), `test_webui_chat_routes.py`, `test_webui_chat_services.py`, `test_webui_chat_settings.py` |
| `4f09146` fix(webui) | `ai/webui/src/chat/runner.py`, `ai/webui/static/app.css`, `chat.js` |
| `e7b0d55` docs(dev) | `dev/reports/report-22173e83-webui-document-proposals.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff bbe147c e7b0d55` touches 16 paths, all in `deliverable.files` or the prompt move.
- **Existing assertions (amendment 1):** exactly three lines changed, each by adding `propose_document` only:
  - `test_webui_chat_routes.py:141`;
  - `test_webui_chat_services.py:289`;
  - `test_webui_chat_settings.py:617–618`, where `("propose_document", "gui")` is added last, the position `GUI_TOOL_NAMES` gives it.
  - No other existing line in `tests/` changed.
- No forbidden file was touched: `ai/core/`, the engine, `approve.py`, the checkers, governance documents, the manifest, the templates, `planner-profile.yaml`, the plugins' screens, Overwatch, READMEs, `dev/design/`, `dev/requirements/` and `dev/task.md`.
- `4f09146` uses `fix(webui)` for code; the deliverable names `feat(webui)`. Report §5.0 item 7 records this. It does not affect the content.
- The issue and change documents were left active, as the deliverable requires.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

- **F-01: Accepts are not serialized across sessions. An undo can overwrite another session's accepted write.**
  - **Location:** `ai/webui/src/services/writer.py` `apply` and `_undo`; `ai/webui/src/chat/runner.py` `accept` (its `work` runs through `_act`, which guards only its own session).
  - **Defect:**
    - `apply` records each written file's earlier bytes and holds them until the linter returns, which can take seconds. On an ERROR, `_undo` writes those bytes back.
    - Nothing keeps a second accept, in another session, from writing the same file in the meantime. For example, the item session and a linked session, or the Project session, of the same work item can accept at the same time.
    - The undo then restores the state from before both accepts. The second accept has already appended its `accepted` decision.
  - **Reproduction (P2):**
    - Fixture: an issue of `e0e0e0e1` at iteration 2, and the linter wrapped with a 1 s delay.
    - Session A (`project`) accepts a change of `e0e0e0e1`. The writer creates the change and writes the reciprocal `change_ref` into the issue, then lints.
    - 0.3 s later, session B (`item-…`) accepts a revision of the issue's `behavior.actual` to `Nine rows (B)`.
    - A answers 422 (`iteration mismatch`) and undoes. B answers 200 with the issue's path, and B's decision event is `accepted`.
    - The issue afterwards reads `behavior.actual: Ten rows`: B's revision is gone, with no error or notice.
  - **Effect:**
    - An accepted revision is silently lost while the session records it as accepted, and the card shows the written path.
    - The proposal's content stays in the session file, so the revision can be proposed again.
    - No key is exposed, and `approvals.yaml` is not involved.
    - The same unsynchronised read, check and write also leaves a narrow window between two creates or two revisions of one document in two sessions. P4, two concurrent group revisions of one change, did not reproduce a loss: both revisions and versions 1.1 and 1.2 were kept.
  - **Criterion affected:** none. FR-06 requires that an ERROR "undoes every write of this accept", and the undo does that. The defect lies in what the undo overwrites.
  - **Remedy (for the planner):** hold one process-wide lock in the writer from the start of `apply` to the end of the linter run or the undo, and run the accept's second validation inside it. That serializes accepts and closes the check-then-write window.
  - **Disposition (P02.11):** low, not security-relevant.
    - It needs two accepts on one work item in two sessions within one linter run, by the single local operator.
    - Recorded in the task register as deferred; remediated when the writer changes for another reason (work item 2c2 adds direct edits through the same writer path), or in a release batch.
    - It does not hold the change open.

### 6.5 Info

None.

**Considered and not a finding**

- **FR-02 enum scope (report §5.0 item 1):** enum rules are checked on the root fields and on groups the Schema requires or the proposal supplies.
  - An optional group the proposal leaves out keeps the template's empty values. For example, `environment.domain` of an issue and `verification.sign_off` of a test are written as `''` although their enums do not allow it.
  - The literal amendment 1 text would make every proposal supply such groups, even when they do not apply.
  - The written documents pass the linter, whose `_ENUMS` cover only root fields of the templates (`test_t1_linter_enums_within_template_schemas`).
  - Recorded as a deviation. The planner should confirm the narrower rule or require the literal one (a one-line change, named in the report).
- **FR-04 group revision of a mapping (report §5.0 item 2):** supplied keys replace those keys, and other keys keep their current values. The FR says "replace that group". The planner cannot clear a key by leaving it out and must give `''`. Replacing the group from the template would blank every key the planner did not repeat. The written result passes the linter (T5). Recorded as a deviation, for the planner to confirm.
- **A proposal in a deleted reply group (P5):** the 2b2b actions act on message and error events only, so a proposal event outlives a delete, edit or regenerate of its group.
  - After the user message was deleted, the view held only the proposal card, still `pending`. Accept answered 200.
  - The next request held the decision line `Proposal p-… accepted: …` without the proposal it refers to.
  - FR-03 and FR-08 do not define proposals under message actions. Report §6.0 records this. It is a design question for 2c2, not a defect on altered lines.
- **A value holding a fence line (P3):** `safe_dump` indents the `` ``` `` line of a multi-line string, and the fence reader takes it as the end of the block. The accept answers 422 (`YAML block does not parse`) and nothing stays written. The linter catches it, as FR-06 intends.
- **The rejection reaches the model twice:** the decision line `Proposal p-… rejected: <reason>` (FR-03) and then the operator message with the same text (FR-08). Both are specified.
- **Supersede key includes op:** FR-03 names uuid, doc and group. A create and a group proposal can never both be valid for the same uuid and doc, so including op changes nothing.
- **`open_item` returns a linked session first,** even when an `item-<uuid>` session also exists. For a uuid chosen by the writer, no item session can exist before the link.
- **Linter paths (P6):** the linter prints project-relative paths (`ai/workspace/change/…`), which `findings_on` matches with the written paths followed by `: `.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "(the commit adding this report)", not `e7b0d55`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-22173e83 is v1.0, status `proposed` ("awaits operator approval"), and issue-22173e83 is `open`, although the change is implemented and merged. The GTach live check named in the change's deployment notes is not yet recorded.
- **O-03:** report §7.0 names the session branch `claude/bold-cannon-ofkfnh`, which is still on `origin` at `e7b0d55`. `e7b0d55` is `origin/main` (fast-forward). The stop branch `claude/great-fermat-n1y8c3` of the first implementing session (prompt notes) is also still on `origin`, at `806278b`.
- **O-04:** a group revision re-dumps the whole yaml block. Comments, quoting and flow style of a hand-written document are normalized inside the block (report §6.0).
- **O-05:** the undo removes a created file but not a workspace folder that `apply` created for it (report §6.0).
- **O-06:** `propose_document` declares `uuid` as a string, while the description allows null. A provider that enforces the schema strictly may refuse a null value (report §6.0).
- **O-07:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-22173e83"
  title: "Verification audit — change-22173e83 document proposals, proposal cards and document writes (web GUI work item 2c1)"
  date: "2026-12-07"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/ (proposals.py, tools.py, runner.py, sessions.py, context.py), ai/webui/src/services/writer.py, ai/webui/src/server.py, ai/webui/static/chat.js, app.css, tests/webui/test_webui_proposals.py, proposal_support.py and three amended tool-set assertions (bbe147c..e7b0d55; change-22173e83)"
  criteria:
    - "prompt-22173e83 (amendment 1) FR-01 to FR-09, test cases T1 to T12 and success criteria"
    - "CON-08: approvals.yaml never written; CON-09: the tool writes only session events"
    - "NFR-05: session files append-only; project writes through write_atomic; undo restores bytes or removes created files"
    - "NFR-02 unchanged"
    - "blocking calls off the event loop on the accept and reject routes"
    - "mutations M1 to M10 against the full offline suite"
    - "regressions: full suite at bbe147c and e7b0d55; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files, the prompt move and the three permitted assertion changes"
    - "defects introduced on lines changed by bbe147c..e7b0d55"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Documents screen, edit before accepting, Ask planner to revise, Edit directly (work item 2c2); git actions; approvals"
    - "Operator live check with oMLX in GTach; here a stub provider and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/services/writer.py apply/_undo; ai/webui/src/chat/runner.py accept"
      description: "F-01: accepts are not serialized across sessions; an accept undone after a linter ERROR restores the earlier bytes of a document that another session's accept revised meanwhile, losing that accepted revision while its decision reads accepted. Deferred to the task register"
  info: []

observations:
  - "O-01: report §7.0 gives its own commit as text, not e7b0d55"
  - "O-02: change-22173e83 v1.0 proposed and issue open although merged; the GTach live check is not yet recorded"
  - "O-03: report branch claude/bold-cannon-ofkfnh and stop branch claude/great-fermat-n1y8c3 are on origin; e7b0d55 is origin/main"
  - "O-04: a group revision normalizes comments and style inside the yaml block"
  - "O-05: undo leaves a workspace folder that apply created"
  - "O-06: propose_document declares uuid as a string although null is allowed"
  - "O-07: tests not run under Python 3.11"

metrics:
  items_audited: 14
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Close change-22173e83 with issue-22173e83, prompt-22173e83 (already closed), report-22173e83 and this audit once the operator's GTach live check is recorded and the planner has confirmed the FR-02 enum scope and the FR-04 group merge deviations: every acceptance criterion is met, all mutations are killed, no regression"
  - "Record F-01 in the task register as deferred (low): serialize accepts with one writer lock spanning validation, writes, linter and undo"

traceability:
  design_refs:
    - "design-7d400678 v1.7 §5.2, §7.2, §7.3, §8.3, §8.4, §9.1, §10.1"
    - "requirements-7d400678 FR-04-01 to FR-04-05, FR-05-01, CON-08, CON-09, NFR-02, NFR-05"
  issue_refs:
    - "issue-22173e83"
  related_audits:
    - { audit_ref: "audit-fba779c0", relationship: "related" }
    - { audit_ref: "audit-b6ea5352", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0): bbe147c 1196 passed, 4 skipped; e7b0d55 1211 passed, 4 skipped. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at both. M1 to M10 each killed (M4 by two more tests than the report names). Probes: loop gap at most 0.051 s with a 1 s blocking linter; an undone accept in one session reverted another session's accepted issue revision (F-01); a fence line in a value is refused by the linter with nothing written; a proposal outlives the delete of its reply group and stays acceptable. Browser check (Chromium 158, Playwright 1.63.0, light and dark): 12 steps pass; the only console line is the specified 422."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial verification audit of change-22173e83"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-22173e83:**
  - Every acceptance criterion (FR-01 to FR-09) is met. FR-02 and FR-04 are met with the deviations of report §5.0 items 1 and 2.
  - Every success criterion is met:
    - T1 to T12 pass, and M1 to M10 fail their tests.
    - There is no failure beyond the baseline. Only the three permitted assertions changed. Both checkers report 0 errors.
    - No project file is written outside the accept route, and `approvals.yaml` is never written.
    - The scope is limited to `deliverable.files` and the prompt move. The session pushed its branch without merging (the operator merged it fast-forward).
  - There is no regression.
  - The only finding is F-01, low. Under the change stop condition it does not hold the change open.
- **Planner actions:**
  - Confirm, or reject, the FR-02 enum scope and the FR-04 group merge deviations (§6.5). A rejection becomes a remediation round (P02.11, at most one).
  - Record F-01 in the task register as deferred (low).
  - Record the operator's GTach live check in change-22173e83 and update its status (O-02).
  - Then close change-22173e83 with issue-22173e83, report-22173e83 and this audit.
  - Update the `dev/task.md` row `7d400678`: 2c1 done; 2c2 to define proposals under message actions (§6.5, P5).
- **Operator check (GTach):** the points of report §6.0, in particular:
  - an oMLX planner proposal of an issue for a new work item: accept it, then check the file, the linter result, the linked session and its status line;
  - a group revision of an approved change: the status reset notice and the stale approval in the stage report;
  - a rejection with a reason, and the planner's revised proposal;
  - whether the oMLX chat template accepts a system message after the first user message (the decision line).
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial verification audit of change-22173e83 |

---

Copyright (c) 2026 William Watson. MIT License.
