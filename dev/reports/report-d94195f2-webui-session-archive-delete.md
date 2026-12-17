# Implementation Report: Web GUI Session Archive, Restore and Permanent Delete

Created: 2026 December 17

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

prompt-d94195f2 (change-d94195f2; operator request R-07, operator decisions 2026-12-17) is implemented.

- **FR-01:** `archived` is in `SETTING_KEYS`. `update(id, {'archived': True})` appends `{type: settings, archived: true}`. `update(id, {'archived': None})` appends `{archived: null}` and removes the key from the entry. `list(query=None, archived=False)` leaves out entries with `archived` true; `archived=True` gives only those. The settings event does not change last use.
- **FR-02:** `SessionStore.remove(session_id)` runs under the store lock. It raises `KeyError` for an unknown session and `ValueError('not archived')` for an entry that is not archived. Otherwise it unlinks `path(session_id)` (`missing_ok`), writes the index without the entry and returns the id.
- **FR-03:** `ChatService.archive(session_id, archived)` and `ChatService.remove(session_id)` give 404 for an unknown session and 409 with the specified messages (running reply or action, Project session, open work item, pending proposal, open review; for remove, not archived). Restore is refused only for an unknown session or a running reply. Each success publishes `state {areas: ['chat']}`. `list_sessions(query, archived=False)` passes `archived` through and adds the Project placeholder only when `archived` is false.
- **FR-04:** `POST /api/chat/sessions/{id}/archive {archived: bool}` returns the entry; any other value of `archived` gives 400 with field `archived`. `POST /api/chat/sessions/{id}/remove` returns `{removed: id}`. `GET /api/chat/sessions?archived=1` lists the archived sessions, and `q` applies to them. Errors are mapped by `guarded` as for the other chat routes.
- **FR-05:** the conversation bar has a header action area (`.cact`) after the title and status. It shows Archive, or Restore and Delete permanently, with the specified confirmation texts and no action while a reply runs. The Sessions pane header has an `Archived` toggle with `aria-pressed`. `app.css` adds `.cact`, `.cact:empty` and the pressed state of the toggle.
- **FR-06:** design-7d400678 v1.19: the §8.0 sentence, the §9.1 sentences, the Status line (`v1.16 to v1.19`) and Version History row 1.19.
- **Result:** the full suite has 1425 passed and 4 skipped, with no failures (baseline: 1415 passed, 4 skipped). V1 to V10 pass, M1 to M9 each fail their tests, smoke S1 to S4 pass, and both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/sessions.py` | FR-01: `archived` in `SETTING_KEYS`, `list(query, archived)`; FR-02: `remove`; module docstring paragraph |
| `ai/webui/src/chat/runner.py` | FR-03: `_archive_action`, `_check_removable`, `archive`, `remove`; `list_sessions(query, archived)`; `open_item` reads all entries (D-02); module docstring paragraph |
| `ai/webui/src/server.py` | FR-04: `archive_session`, `remove_session` and their routes; `archived=1` in `list_sessions`; module and `_add_chat_routes` docstring paragraphs |
| `ai/webui/static/chat.js` | FR-05: `headActions`, `renderHeadActions`, `archiveAction`, `restoreAction`, `removeAction`, the `Archived` toggle, `loadList` parameters and request counter (D-04); header paragraph |
| `ai/webui/static/app.css` | FR-05: `.cact`, `.cact:empty`, `.cses .b[aria-pressed="true"]`; header line |
| `dev/design/design-7d400678-web-gui.md` | FR-06: §8.0 and §9.1 sentences, Status line, Version History 1.19 |
| `tests/webui/test_webui_session_archive.py` | New: V1 to V10 |
| `dev/prompt/prompt-d94195f2-webui-session-archive-delete.md` → `dev/prompt/closed/` | Prompt closed (`git mv`) |
| `dev/reports/report-d94195f2-webui-session-archive-delete.md` | New (this report) |

No existing assertion changed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Suite

| Run | `python3 -m pytest tests/engine tests/webui tests/core -q` |
|---|---|
| Baseline (`0944679`, after installing the engine and webui requirements and pytest) | 1415 passed, 4 skipped |
| Final (`2366194`) | 1425 passed, 4 skipped |

The first baseline attempt had 6 collection errors because `openai` was not installed. Installing `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and `pytest` removed them; the baseline above was taken after that.

### 3.2 V1 to V10 (`tests/webui/test_webui_session_archive.py`)

| Test | Result |
|---|---|
| V1 `test_v1_archive_hides_the_session` | Pass: not listed; `list(archived=True)` lists it, also with a matching `q`; the file gained one line `{type, archived, time}` and the earlier lines are unchanged |
| V2 `test_v2_restore_and_rebuild` | Pass: last use unchanged by the settings event; rebuilt index has `archived: true` after archive and no `archived` key after restore; listed again after restore |
| V3 `test_v3_remove` | Pass: not archived gives `ValueError` and the file is byte-identical; unknown gives `KeyError`; archived: file and entry gone, also after a rebuild |
| V4 `test_v4_project_session` | Pass: archive and remove give 409 with the Project message, for the placeholder and for a used Project session; nothing written, nothing published; unknown id 404 |
| V5 `test_v5_open_and_closed_work_item` | Pass: `item-aaaaaaa1` and a new session linked to `aaaaaaa1` give 409 naming the uuid; `item-ccccccc3` (closed) is archived and one state event is published; `open_item('ccccccc3')` opens it archived (edge case) |
| V6 `test_v6_pending_proposal_and_open_review` | Pass: 409 naming `p-0000abcd` (archive, and remove of an archived session); 409 naming `r-0000abcd`; after the proposal is rejected, archive succeeds |
| V7 `test_v7_running_reply` | Pass: 409 `A reply of this session is running` for archive, restore and remove with `running` set, and for archive with `_acting` set; nothing written or published |
| V8 `test_v8_routes` | Pass: `archived: "yes"` and a missing value give 400 field `archived`; archive, `archived=1` list (no Project placeholder), `q` filter, restore, remove refused before archive (409), archive, remove (`{removed: id}`); exactly four `state {areas: [chat]}` events |
| V9 `test_v9_routes_refuse` | Pass: no token 403, no cookie 401, foreign Origin 403, for both routes; `..%2Fx` and `x` give 404; no file changed |
| V10 `test_v10_front_end_static_checks` | Pass: labels, both confirm texts, `window.confirm` before the `/archive` and `/remove` POST in each action, `runBusy`, `openSession('project')`, no action while `v.reply`, `aria-pressed`, `archived=1`, the request counter in `loadList`, no inline style, script or `innerHTML` |

### 3.3 Mutations

Each mutation was applied to its own copy of the final working tree (`2366194`, without `.git`), and the full offline suite was run in that copy. An unmutated copy (M0) is the control.

| Mutation | Failed tests | Result |
|---|---|---|
| M0 (control) | none; 1425 passed, 4 skipped | Same as the final run |
| M1 `archived` not in `SETTING_KEYS` | V1, V2 | Killed (V2 as required) |
| M2 `list()` does not filter `archived` | V1, V2, V8 | Killed (V1 as required) |
| M3 `remove()` without the archived check | V3 | Killed |
| M4 Project refusal removed | V4, V8 | Killed (V4 as required) |
| M5 open work item refusal removed | V5 | Killed |
| M6 pending proposal refusal removed | V6 | Killed |
| M7 running refusal removed | V7 | Killed |
| M8 `archived` body check removed | V8 | Killed |
| M9 `window.confirm` removed before the remove POST | V10 | Killed |

In each mutated copy, only `test_webui_session_archive.py` tests failed. The mutations were also run once on the tree before the `loadList` counter (D-04) was added, with the same failed tests.

### 3.4 Smoke (Headless Chromium 1440x900, Node Playwright)

The GUI ran on the `fixture_project.py` project with the `chat_support.CONFIG` configuration and a `StubProvider` text reply, at `127.0.0.1:8731`. Every dialog was accepted.

| Step | Result |
|---|---|
| S1 | New session, message `Smoke archive one` (the session takes it as title). Archive, dialog `Archive the session "Smoke archive one"? It is hidden from the list and can be restored.`: the session leaves the list (`["Project"]`) and the Project session opens. Pass |
| S2 | `Archived` (aria-pressed `true`) lists `["Smoke archive one"]` without Project, also 600 ms after the session is opened. Opened: header `Restore`, `Delete permanently`. Restore: the header shows Archive, the session leaves the archived list and is back in the list. Pass |
| S3 | Archive again, open it from the archived list, Delete permanently, dialog `Delete the session "Smoke archive one" permanently? This cannot be undone.`: the Project session opens; the session is in neither list; `<id>.jsonl` and its index entry are removed. Pass |
| S4 | The Project session shows no header action, at the start and after S3. Pass |

- **Console (final run):** no message, no page error, no failed response.
- **First smoke run:** the S2 screenshot showed `Project` in the archived list. A list request sent before the toggle (by the archive action and the debounced state event, without `archived=1`) was answered after the toggle's request and replaced the list. D-04 fixes this; S2 now also reads the list 600 ms after opening the session.
- **Second run:** one `404 GET /api/chat/context?session=<deleted id>`, see O-04.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (output identical to the baseline) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The 4 linter warnings are pre-existing (`metadata.schema_type` missing in three design documents; one anchor in design-eb782f83).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- **D-01 (FR-03, threads):** the prompt describes `archive` and `remove` as blocking methods run in a worker thread from the routes, with the publish inside them. `EventHub.publish` uses `asyncio.Queue.put_nowait`, which is not thread-safe. The methods are therefore `async`: they read the entry in a worker thread, check `running` and `_acting` on the event loop, mark the session in `_acting` (so no reply or action starts meanwhile), run the remaining checks and the store write in a worker thread, and publish on the event loop. The routes await them. The check order and messages are as specified.
- **D-02 (FR-03, `open_item`):** with FR-01, `store.list()` leaves out archived entries. `open_item` used `store.list()` to find a linked session, so an archived linked session of a closed work item would no longer be found, and a new empty item session would be created. `open_item` now reads all entries, sorted by last use as before. Without archived sessions, its behaviour is unchanged.
- **D-03 (FR-03, order):** for `remove`, the not-archived refusal comes right after the Project refusal and before the work item, proposal and review checks. The prompt names it as "additionally" without a position.
- **D-04 (FR-05, addition):** `loadList` keeps a request counter and draws only the response of its latest request, also for an error. Without it, the smoke showed the active list under a pressed `Archived` toggle (§3.4). V10 checks the counter.
- **D-05 (FR-06, placement):** §8.0 has no paragraph of its own, only §8.1 to §8.4. The §8.0 sentence is a new paragraph under the §8.0 heading, without the leading space. The §9.1 sentences are appended to the `settings` bullet. The text is as specified.
- **D-06 (FR-03, restore):** restoring a session that is not archived writes nothing and returns the entry (with a state event). For the unused Project session this returns the placeholder instead of raising `KeyError` from `update`.

No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: design §9.1 already uses "archived" for FR-13-05 (a session rendered to `ai/workspace/trace/session-<uuid>.md` and removed from `sessions/`), including "Deleted text leaves the file only when the session is archived". The new archive keeps the file, so the two meanings now stand in the same section.
- O-02: the open review check follows `reviews.annotate` without `_supersede_changed`. An open review whose content changed blocks archive until the session view is built once, which supersedes it.
- O-03: the open work item check uses `item_status`, which uses the hub's cached work items, so a work item closed very recently may still count as open until the next workspace state event.
- O-04: a context request sent when a session is opened can be answered after a Delete permanently made within milliseconds, giving one 404 in the console; `refreshContext` catches it and clears the indicator. With a 500 ms pause before the click the smoke shows no failed response.
- O-05: a message can still be sent to an archived session through the API (only the GUI's header actions are new); the session stays archived.
- O-06: `..%2Fx` reaches the handler decoded as `../x`; the 404 comes from `sessions.valid_id` through `ChatService.entry`, before any file access.
- O-07: the local `origin/main` was force-updated by `git fetch` at the start (`67e4d23...0944679`); the session branch already equalled the new `origin/main`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/gifted-heisenberg-s5376i`
- **Starting commit:** `0944679`, equal to `origin/main` after `git fetch` at the start of the session (it includes the merge of change-fede76db and the commit adding this prompt, `a54cd35`)

| Commit | Message |
|---|---|
| `f15c641` | docs(dev): design-7d400678 v1.19, session archive, restore and permanent delete |
| `6ef1310` | feat(webui): archive, restore and permanently delete chat sessions |
| `2366194` | test(webui): change-d94195f2 V1 to V10 |

These commits are followed by the commit that adds this report and moves the prompt to `dev/prompt/closed/`. A commit cannot name its own hash, so that hash is given in the session's final message.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial report: implementation complete; tests, mutations, smoke, governance checks and commits |

---

Copyright (c) 2026 William Watson. MIT License.
