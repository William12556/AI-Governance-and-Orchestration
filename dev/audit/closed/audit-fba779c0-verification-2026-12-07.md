# Verification Audit — Message Actions and Settings Events (change-fba779c0)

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

- **Subject:** change-fba779c0 (web GUI work item 2b2b). The claims audited are issue-fba779c0 v1.0, change-fba779c0 v1.0, prompt-fba779c0 (closed) and report-fba779c0 v1.0.
  - Commits: `52f994b` (design v1.7), `6cedea8` (feat(webui)) and `811309b` (test(webui)). The report and the prompt move are in `0f9e944`.
  - Range requested: `d042ecc..0f9e944`. `d042ecc` is the planner's triple commit and the starting commit named in report §7.0.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-08 are implemented. The 9 added test cases (T1 to T9) are present and pass (§3.0).
  - **Design v1.7 (FR-08):** `52f994b` changes only the design document. Edits (a) to (e) of `deliverable.design_text`, applied by script to the `d042ecc` text, reproduce the `52f994b` file byte for byte (§3.2).
  - **NFR-05:** deletion and settings are new lines. A probe on a pre-v1.7 file deleted and edited through the routes; the file before the actions is a byte-identical prefix of the file after (§3.3).
  - **CON-08, CON-09, NFR-02:** `tools.py` is unchanged; the new code adds no tool, no log call, no subprocess and no file write other than `_append_line` and `write_atomic` (§3.3).
  - **Off the loop:** with `read_events` blocking 1 s, the largest event-loop gap on the three new routes was at most 0.036 s (§3.4).
  - **Mutations:** M1 to M7 were re-run against the full offline suite. Each was killed, with the same failing tests and counts as report §3.0 (§4.0).
  - **Suite:** `d042ecc` 1187 passed, 4 skipped; `0f9e944` 1196 passed, 4 skipped. Both checkers report 0 errors at both commits (§5.1).
  - **Commit scope:** the paths changed are limited to `deliverable.files` and the prompt move (§5.2).
  - **Browser check:** 9 steps in headless Chromium, light and dark. All pass, with no console message (§3.5).
  - **Findings:** one low finding, F-01. Regenerate uses the model and profile chosen in the composer but does not record them on the session. After the reply, the pickers, the index entry and the next default return to the earlier choice (§6.4).
- **Recommendation:** no unmet acceptance criterion, no regression and no introduced defect of medium severity or higher. change-fba779c0 can close after the operator's live check in GTach; F-01 is recorded in the task register as deferred (P02.11) (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/amazing-franklin-vvduor` was at `0f9e944` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - design-7d400678 at `d042ecc` and `52f994b`;
  - audit-b6ea5352 (layout, and O-04, which this change answers).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `0f9e944` (the checkout) and in a detached worktree at `d042ecc`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Design text:** a script parsed `deliverable.design_text` from the closed prompt, applied edits (a) to (e) to the design at `d042ecc` (each target found exactly once) and compared the result with the design at `52f994b`.
- **Code review:** `git diff d042ecc 0f9e944` was read line by line against FR-01 to FR-07, together with the call sites it depends on: `SessionStore._append_line`, `create`, `_put`, `ChatService.entry`, `_profile`, `_model`, `_run`, `context._paired`, and `chat.js` `renderPickers`, `loadSession`, `onMessage`, `sendMessage`.
- **Mutations:** each of M1 to M7 was applied to its own detached worktree at `0f9e944`, and the full offline suite was run on each, four worktrees in parallel. The worktrees were then removed (§4.0).
- **Probes** (a pytest module in the session scratchpad, not committed). All of them exercise lines the change altered:
  - P1: event-loop lag on delete, edit and regenerate, with `SessionStore.read_events` blocking 1 s.
  - P2: regenerate with a model other than the session's.
  - P3: a session file written before v1.7 (no ids), index rebuilt: delete `l1` and edit `l3` through the routes, then rebuild the index again.
  - P4: delete, edit, messages, regenerate and delete posted concurrently on one session.
  - P5: a new session titled by its first message, that message edited away, a second first message sent, then the index rebuilt.
- **Browser check:** headless Chromium (Playwright 1.63.0, driven from Node; the server ran in a separate Python process), 1440 × 900, light and dark, clipboard permission granted, dialogs accepted. The server came from `server.create_app` on a fixture project (`fixture_project.build`), with a stub provider that answers `Answer <n> by <model> to: <last user message>` and waits 3 s for a message containing `slow`.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `0f9e944` | Result |
|---|---|---|---|
| FR-01 | New message and error events get `e-<8 hex>`; an event read without an id gets `l<n>` (line number, every line counted); ids unique in a session | `sessions.py` `new_event_id`, `append` (`EVENT_ID_TYPES`), `read_events` (`seen`; a missing or repeated id takes `l<n>`). T1, M1, P3 | Met |
| FR-02 | Delete event hides named events; `visible()` without delete, settings and hidden events; view, request and count use visible events; count recomputed; deleted events stay in the file | `visible_events`, `message_count`, `SessionStore.visible`, `delete`; `runner.py` `view` and `_build` use `visible`; no `read_events` call is left in `runner.py`; `context._paired` leaves out a tool result without its call. T2, T7, M2, M7 | Met |
| FR-03 | Reply group; delete route for an operator message (with its group) or any other visible message or error event (its group); 404 unknown or hidden; 409 running; returns the view | `runner.py` `_actionable`, `_find`, `reply_group`, `_act`, `delete_event`; `server.py` route. T3, M3, P4 | Met |
| FR-04 | Edit route: visible operator message only (400, 404, 409); deletes it and every later visible message and error event; `{content, view}`; chat replaces non-empty input only after confirmation | `runner.py` `edit`; `chat.js` `editAction` (confirmation before the request when the input holds other text). T4, M4. Browser check | Met |
| FR-05 | Regenerate route: last visible operator message required (400; 409); delete the group after it; new reply without a new operator message; model and profile chosen as for messages; 202 `{reply}`; `start` refactored without behaviour change | `runner.py` `regenerate`, `_begin`, `_check_choice`, `_check_idle`; `start` through `_begin`. T5, M5. Existing chat tests unchanged and passing. See F-01 | Met |
| FR-06 | Settings events from `update()` (`custom`, `max_rounds`; null = removed), `replace_profile()` (`profile`) and the first-message title (`title`); rebuild applies user messages and settings in file order; title of a new session: last settings title, else from created time; visible count | `sessions.py` `SETTING_KEYS`, `update` (only changed values), `replace_profile`, `append` (title event), `_entry_from_events`, `_title_from_created`. T6, M6, P3, P5 | Met |
| FR-07 | Edit and Delete on operator messages; Copy, Delete, and Regenerate (last group only) on a group's last assistant message; confirmation text; hidden while running; view, list and indicator refreshed | `chat.js` `renderEvents(events, running)`, `actionRow`, `deleteAction`, `copyAction` (`navigator.clipboard.writeText`, `Copied` for 1.5 s), `regenerateAction`, `act` (`loadList`, `refreshContext`); `app.css` `.mact`. T8. Browser check. The two FR-07 deviations of report §5.0 are recorded there | Met |
| FR-08 | Design v1.7 text exactly, in a separate first commit with the given message | `52f994b`, first in the range, message as specified, one path. §3.2 | Met |

### 3.2 Design v1.7 Against `design_text`

| Edit | Target in the `d042ecc` design | Result at `52f994b` |
|---|---|---|
| (a) | Status line `2026-12-04 (v1.4 to v1.6).` | Replaced as given |
| (b) | §8.2, after item 3 of the numbered list | Paragraph `Message actions (v1.7, FR-03-06): …` added, separated by blank lines |
| (c) | §9.1 row `ai/chat/sessions/<id>.jsonl`; bullet `Sessions are append-only: …` | Event list replaced; the `delete`/`settings` bullet added after that bullet |
| (d) | §14.0 row 2, `2b2 settings drawer, … delete and regenerate)` | Replaced as given |
| (e) | Version History | Row 1.7 added after row 1.6 |

- The script result equals the `52f994b` file exactly. The commit changes 7 lines and removes 3, all within (a) to (e).
- The paragraph in (b) contains `e-<8 hex>` and `l<line number>` unquoted, as the design text gives them. A Markdown renderer may treat them as HTML tags; this is a matter of the approved text, not of the implementation.

### 3.3 NFR-05, CON-08, CON-09, NFR-02

- The new writes to a session file are `_append_line` calls: the delete event in `delete`, and the settings events in `append`, `update` and `replace_profile`. `index.json` is written by `_put` or `_write_index`, both `write_atomic`, under the store's lock.
- No added line opens, truncates, renames or unlinks a file (grep of the added lines in `ai/`).
- **T2** checks that the file before a delete is a byte-identical prefix of the file after, with exactly one added line.
- **P3:** a pre-v1.7 file of four messages without ids. After a delete of `l1` and an edit of `l3` through the routes, the original bytes are a prefix of the file. The view showed `old q2, old a2` after the delete; the edit returned `old q2` and a count of 0. A second rebuild kept the model and profile of the first user message and the count 0.
- `ai/webui/src/chat/tools.py` is unchanged. The routes act on the GUI's own session files on the operator's request; no model output reaches them.
- The added code contains no `log` call, no `subprocess` and no provider access beyond the existing `_run`. The routes return the view or the message text, which the session file already holds.

### 3.4 Blocking Work off the Event Loop

| Route (P1, `read_events` blocking 1 s) | Status | Largest loop gap |
|---|---|---|
| `POST /api/chat/sessions/{id}/delete` | 200 | 0.007 s |
| `POST /api/chat/sessions/{id}/edit` | 200 | 0.007 s |
| `POST /api/chat/sessions/{id}/regenerate` | 202 | 0.036 s |

- `delete_event` and `edit` run their work through `_act`, in `asyncio.to_thread`. `regenerate` runs its `prepare` (reading and deleting) in `asyncio.to_thread` inside `_begin`.
- `_begin` reads the index entry on the loop, as `start` did before the refactor.
- **P4:** of five concurrent actions on one session, one (`messages`) was accepted and the other four answered 409. `_check_idle` and `_acting.add` run with no `await` between them, and `_begin` sets `running` before its first `await`. Every line of the file parsed afterwards.

### 3.5 Browser Check (FR-04, FR-05, FR-07)

| Step | Light | Dark |
|---|---|---|
| Two exchanges: operator messages show `Edit, Delete`; groups show `Copy, Delete`; `Regenerate` on the last group only | pass | pass |
| Copy: the clipboard holds the last reply; the button reads `Copied` | pass | pass |
| Regenerate with `local/other-model` selected: the last reply is replaced by one from `other-model`; still two operator messages | pass | pass |
| Model picker after that regenerate | `local/planner-model` (F-01) | the same |
| Edit with `draft text` in the input: dialog `Replace the text in the input with this message?`; the input holds `Second question`; it and its reply removed | pass | pass |
| Delete a reply: dialog `Delete this reply?`; reply removed | pass | pass |
| Delete an operator message: dialog `Delete this message and its reply?`; both removed; the list shows `1 message` | pass | pass |
| While a 3 s reply ran: no action row; after it: three action rows | pass | pass |
| Console | no message | no message |

- The index rebuild after a reload (report §3.0, last smoke step) was not repeated in the browser. T6, P3 and P5 cover the rebuilt entry, and the title is read from the entry.

### 3.6 Test Cases

| Test | Test function | Result |
|---|---|---|
| T1 | `test_t1_event_ids` | Present, pass |
| T2 | `test_t2_delete_hides_events` | Present, pass |
| T3 | `test_t3_delete_route` | Present, pass |
| T4 | `test_t4_edit_route` | Present, pass |
| T5 | `test_t5_regenerate_route` | Present, pass |
| T6 | `test_t6_settings_events_survive_rebuild` | Present, pass |
| T7 | `test_t7_build_after_delete_in_tool_round` | Present, pass |
| T8 | `test_t8_front_end_static_checks` | Present, pass |
| T9 | `test_t9_action_routes_refuse` | Present, pass |

- The 9 cases are all in the new file `tests/webui/test_webui_chat_actions.py`. This matches 1196 − 1187.
- No existing test file was changed.
- Each test covers its prompt scenario. T3 adds an unknown session (404); T4 adds an edit of the already-edited message (404); T6 also checks that an unchanged `max_rounds` writes no event.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `0f9e944`. The full offline suite was run on each.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| M1 | `read_events`: `if not isinstance(eid, str) or not eid or eid in seen:` → `if isinstance(eid, str) and eid in seen:` (no derived id for an event without one) | 1 failed, 1195 passed | T1 | same |
| M2 | `visible_events`: the delete-event condition → `if False:` | 6 failed, 1190 passed | T2, T3, T4, T5, T6, T7 | same |
| M3 | `reply_group`: for an operator message, `return [events[index]["id"]]` | 1 failed, 1195 passed | T3 | same |
| M4 | `edit`: delete `[events[index]["id"]]` only | 1 failed, 1195 passed | T4 | same |
| M5 | `regenerate` `prepare`: append a copy of the last operator message | 1 failed, 1195 passed | T5 | same |
| M6 | `_entry_from_events`: `elif e.get("type") == "settings":` → `elif False:` | 1 failed, 1195 passed | T6 | same |
| M7 | `SessionStore.delete`: entry without the recomputed `messages` | 5 failed, 1191 passed | T2, T3, T4, T5, T6 | same |

All seven mutations are killed by their named tests. No mutation survives. The mutated lines were chosen here; report §3.0 does not record its exact edits, so only the failing tests and counts are compared.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `d042ecc` (baseline) | 1187 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `0f9e944` (after) | 1196 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.0 and §4.0.
- The four linter warnings are the baseline's: the YAML `schema_type` warnings on design-14e05e35, design-7d400678 and design-eb782f83, and one anchor in design-eb782f83.
- The 9 additional passes are the 9 added cases. `ai/core/`, the engine and `tools.py` are unchanged.
- The existing tests of the refactored `start`, of `_paired` (change-6f872f37) and of `rebuild_index` pass unchanged.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `52f994b` docs(dev) | `dev/design/design-7d400678-web-gui.md` |
| `6cedea8` feat(webui) | `ai/webui/src/chat/context.py`, `runner.py`, `sessions.py`, `ai/webui/src/server.py`, `ai/webui/static/app.css`, `chat.js` |
| `811309b` test(webui) | `tests/webui/test_webui_chat_actions.py` (new) |
| `0f9e944` docs(dev) | `dev/reports/report-fba779c0-webui-message-actions.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff d042ecc 0f9e944` touches 10 paths, all in `deliverable.files` or the prompt move. `context.py` ("modified only if needed") was changed for FR-02 (tool result without its call), which T7 requires.
- No forbidden file was touched: `ai/core/`, the engine, `approve.py`, the checkers, governance documents, the manifest, `planner-profile.yaml`, other plugins, Overwatch, READMEs, `dev/requirements/` and `dev/task.md`. In `dev/design/`, only design-7d400678 changed.
- The test commit is `test(webui)`, not `test` as `deliverable.format_requirements` names it. This does not affect the content.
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

- **F-01: Regenerate does not record the model and profile it used. The session and the pickers return to the earlier choice.**
  - **Location:** `ai/webui/src/chat/runner.py` `ChatService.regenerate` (its `prepare` records nothing); `ai/webui/static/chat.js` `regenerateAction` → `loadSession` → `renderPickers`.
  - **Defect:** `POST …/messages` records the chosen model and profile on the session: the user message carries them, and `append()` and `rebuild_index` copy them into the entry. `regenerate` chooses them the same way through `_begin` but appends no user message and records nothing else. The entry keeps the previous model and profile. `renderPickers` selects `session.model` and `session.profile` on every render.
  - **Reproduction:**
    - P2: a session with a user message on `planner-model`; `POST …/regenerate {model: "local/other-model"}`. The new reply's event has model `other-model`. `GET /api/chat/sessions/{id}` gives `session.model` `planner-model`.
    - Browser check: with `local/other-model` selected, Regenerate produced a reply from `other-model`. After the action, the composer's model picker showed `local/planner-model`, in light and dark.
  - **Effect:**
    - The operator's selection is silently reset. The next Regenerate, or the next message, uses the earlier model unless the operator selects again.
    - The index entry, the Model tab and the context indicator name a model that did not write the last reply. The same applies to a profile chosen for Regenerate.
    - No data is lost, and no key or file is affected.
  - **Criterion affected:** none. FR-05 requires model and profile to be "chosen as POST .../messages does"; the choice is made that way. Recording the choice is not stated, but the messages route does record it, and the session then differs from what the operator selected.
  - **Remedy (for the planner):** in `regenerate`, when the chosen model or profile differs from the entry, store them in the entry and record them in a settings event, so the live entry and a rebuilt index agree (FR-06 rebuild already applies any settings key).
  - **Disposition (P02.11):** low, not security-relevant. Recorded in the task register as deferred; remediated when the code changes for another reason, or in a release batch. It does not hold the change open.

### 6.5 Info

None.

**Considered and not a finding**

- **Regenerate on an unanswered last operator message** (report §5.0): FR-07 names Regenerate on the last reply group only. Without a group, the button appears on the last operator message. FR-05 allows the action, and T5 tests it. The deviation is recorded.
- **Edit confirmation before the request:** FR-04 asks for a confirmation before the input is replaced. `editAction` asks before posting, so declining leaves the session unchanged rather than deleting without filling the input. This is the safer reading; report §6.0 records it.
- **`_paired` leaves out any tool result that does not follow an assistant message with tool calls.** Before, such a result was sent. In a file the GUI writes, a tool result always follows its call, so only a delete can create one. The change-6f872f37 tests pass unchanged.
- **Rebuild takes model and profile from user messages only** (report §6.0). FR-06 requires this, and it is what `append()` does. A deleted user message still sets them, as it did in the live entry when it was appended.
- **Settings keys in rebuild:** `_entry_from_events` applies every key of a settings event except `type`, `time` and `id`, so a malformed event could overwrite fields such as `kind`. Only the GUI writes these events, with the keys `custom`, `max_rounds`, `profile` and `title`.
- **Retitling after the first message is deleted:** a new session whose count returns to 0 is retitled by its next first message (P5: `Alpha`, then `Beta`, the same live and rebuilt). This follows FR-09 of change-b6ea5352 and FR-06's "last settings title".
- **An `e-` id collision** (32 random bits) within a session would give the later event `l<n>` on read. A delete then names the right event, because ids are taken from the read view.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "(the commit adding this report)", not `0f9e944`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-fba779c0 is v1.0, status `approved`. Its validation criteria and deployment notes name an operator live check in GTach, which is not yet recorded.
- **O-03:** report §3.0 records one console line per run, a 404 for `/favicon.ico`. This check (Node Playwright 1.63.0) recorded no console message. Neither is a script error.
- **O-04:** a new session that has no title event is rebuilt with `New session <created>`, where the rebuilt `created` is the first event time in the file (for example a settings event), not the creation time, which is not stored. The rebuilt title can therefore differ in the minute from the live title. The rule follows FR-06; `created` was never stored (pre-existing).
- **O-05:** the profile and model a session receives at creation are not written to its file, so a session rebuilt before its first message loses them (pre-existing; report §6.0).
- **O-06:** report §7.0 names the session branch `claude/cool-galileo-h35fqv`, which is still on `origin` at `0f9e944`. `0f9e944` is `origin/main` (fast-forward).
- **O-07:** the tests were not run under Python 3.11 (Python 3.13.18 here).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-fba779c0"
  title: "Verification audit — change-fba779c0 message actions and settings events (web GUI work item 2b2b)"
  date: "2026-12-07"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/ (context.py, runner.py, sessions.py), ai/webui/src/server.py, ai/webui/static/chat.js, app.css, tests/webui/test_webui_chat_actions.py, dev/design/design-7d400678-web-gui.md v1.7 (d042ecc..0f9e944; change-fba779c0)"
  criteria:
    - "prompt-fba779c0 FR-01 to FR-08, test cases T1 to T9 and success criteria"
    - "design v1.7 commit against deliverable.design_text (edits a to e)"
    - "NFR-05: no session file rewritten; deletes and settings appended; index.json only through write_atomic"
    - "CON-08, CON-09, NFR-02 unchanged"
    - "blocking calls off the event loop on the three new routes"
    - "mutations M1 to M7 against the full offline suite"
    - "regressions: full suite at d042ecc and 0f9e944; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by d042ecc..0f9e944"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Session archive, the reasoning level and proposals (out of scope of the change)"
    - "Operator live check with oMLX in GTach; here a stub provider and headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/runner.py ChatService.regenerate; ai/webui/static/chat.js regenerateAction/renderPickers"
      description: "F-01: regenerate uses the chosen model and profile but records neither on the session; the entry, the Model tab, the context indicator and the composer pickers return to the earlier choice after the reply. Deferred to the task register"
  info: []

observations:
  - "O-01: report §7.0 gives its own commit as text, not 0f9e944"
  - "O-02: change-fba779c0 v1.0 approved; the GTach live check is not yet recorded"
  - "O-03: report's favicon 404 console line not reproduced (no console message here)"
  - "O-04: rebuilt title of an untitled new session uses the first event time as created; may differ from the live title"
  - "O-05: profile and model given at creation are not in the session file (pre-existing)"
  - "O-06: report branch claude/cool-galileo-h35fqv is on origin; 0f9e944 is origin/main"
  - "O-07: tests not run under Python 3.11"

metrics:
  items_audited: 10
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Close change-fba779c0 with issue-fba779c0, prompt-fba779c0 (already closed), report-fba779c0 and this audit once the operator's GTach live check is recorded: every acceptance criterion is met, all mutations are killed, no regression"
  - "Record F-01 in the task register as deferred (low): record the model and profile chosen for regenerate on the session, with a settings event"

traceability:
  design_refs:
    - "design-7d400678 v1.7 §8.2, §9.1, §14.0"
    - "requirements-7d400678 FR-03-06, NFR-05, CON-08, CON-09, NFR-02"
  issue_refs:
    - "issue-fba779c0"
  related_audits:
    - { audit_ref: "audit-b6ea5352", relationship: "related" }
    - { audit_ref: "audit-e534ddb0", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0): d042ecc 1187 passed, 4 skipped; 0f9e944 1196 passed, 4 skipped. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at both. Design v1.7 equals the d042ecc design with design_text (a) to (e) applied, byte for byte. M1 to M7 each killed by its named tests with the report's counts. Probes: loop gap at most 0.036 s on the three new routes with a 1 s blocking read; pre-v1.7 file deleted and edited through the routes with its bytes kept as a prefix; five concurrent actions: one accepted, four 409; retitle and rebuild agree. Browser check (Chromium, Playwright 1.63.0, light and dark): 9 steps pass, no console message; the model picker returns to planner-model after a regenerate with other-model (F-01)."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial verification audit of change-fba779c0"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-fba779c0:**
  - Every acceptance criterion (FR-01 to FR-08) is met, including the design v1.7 text.
  - Every success criterion is met: T1 to T9 pass, M1 to M7 fail their tests, no failure beyond the baseline, both checkers report 0 errors, no session file is rewritten, the scope is limited to `deliverable.files`, and the session pushed its branch without merging (the operator merged it fast-forward).
  - There is no regression.
  - The only finding is F-01, low. Under the change stop condition it does not hold the change open.
- **Planner actions:**
  - Record F-01 in the task register as deferred (low).
  - Record the operator's GTach live check in change-fba779c0 (O-02).
  - Then close change-fba779c0 with issue-fba779c0, report-fba779c0 and this audit.
  - Update the `dev/task.md` row `7d400678`: 2b2b done; audit-b6ea5352 O-04 answered by the settings events.
- **Operator check (GTach):** the points of report §6.0, in particular:
  - edit, delete, copy and regenerate with the oMLX planner model;
  - `ai/chat/sessions/index.json` deleted, then settings, profile and titles returned;
  - an existing pre-v1.7 session: old messages take `l<n>` ids and can be deleted.
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial verification audit of change-fba779c0 |

---

Copyright (c) 2026 William Watson. MIT License.
