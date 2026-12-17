# Verification Audit — Web GUI Session Archive, Restore and Permanent Delete (change-d94195f2)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Deviations](#40-deviations)
- [5.0 Mutations](#50-mutations)
- [6.0 Assessed Items](#60-assessed-items)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Closure Recommendation](#110-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-d94195f2, which adds archive, restore and permanent delete of chat sessions to the web GUI. The audited claims are in change-d94195f2 v1.1, prompt-d94195f2 (closed) and report-d94195f2 v1.0. The merged code was read and run.
  - Range: `0944679..09496f7`, four commits from `f15c641` to `09496f7`. They were merged into `main` by the merge commit `ea2c167`, because `main` had moved (change-e7d4d183, `41ab663` to `c93b5d2`).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request asked for attention to three areas:
  - D-01: the async `archive` and `remove`, and how they mark the session in `_acting`;
  - the security of the remove route;
  - report observations O-01, O-02 and O-05.

  This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-06 are met as written, with the prompt's precisions (§3.1).
  - **Suite:** `0944679` gives 1415 passed and 4 skipped. `09496f7` gives 1425 passed and 4 skipped. Both match report §3.1. `ea2c167` (current `main`) gives 1431 passed and 4 skipped. The 6 additional tests come from change-e7d4d183.
  - **Checkers:** at `ea2c167`, `linter.py dev` gives 0 errors and 4 warnings, and `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M9 were re-run on the full suite at `ea2c167`. Each is killed, and each fails exactly the tests that report §3.3 names (§5.0).
  - **Deviations:** D-01 to D-06 are justified (§4.0).
- **Assessed items:**
  - D-01 is sound. The check and the `_acting` mark run with no `await` between them. The publish runs on the event loop, which `EventHub.publish` requires. No path was found by which a reply, a message action or a review is written into a session between its checks and its archive or removal. One exploratory mutation that removes the mark survives, which is a test gap (§6.1).
  - **Remove route:** only `<id>.jsonl` under `ai/chat/sessions/` can be deleted, and only for an id that passes `valid_id` and has an archived index entry. Eleven hostile ids each gave 404 and changed no file. A symlinked session file is unlinked as a link, and its target is kept (§6.2).
  - **Report O-01:** confirmed. A §9.1 sentence on a line the change altered now contradicts the new archive state. This is F-01 (§6.3).
  - **Report O-02:** confirmed. The deviation is conservative: it can refuse an archive but never permit a wrong one.
  - **Report O-05:** confirmed, but incomplete. The GUI composer also sends to an open archived session, not only the API.
- **Findings:** one, F-01 (low, documentation, not security-relevant).
- **Recommendation:** the change stop condition (P02.11) is met. Close the change after the operator live check in solax-modbus (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** session branch `claude/charming-wright-hvdoue`, equal to `origin/main` (`ea2c167`) at the start. `git diff c93b5d2 ea2c167` lists exactly the nine files of `0944679..09496f7`, and `git diff 09496f7 ea2c167` lists only change-e7d4d183 files. The merge therefore carries the change unaltered.
- **Documents read:**
  - governance P02.10 and P02.11; `dev/README.md` §7.0;
  - change-d94195f2 v1.1, prompt-d94195f2 (closed) and report-d94195f2 v1.0;
  - audit-fede76db-verification-2026-12-17, whose layout this audit follows.
- **Environment:** Linux container, Python 3.13.18. A virtual environment was built from `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest (`mcp` 1.30.0).
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` at `ea2c167`, and in `git archive` extracts of `0944679` and `09496f7`;
  - `linter.py dev` and `protocol_checker.py dev` at `ea2c167`.
- **Code review:** `git diff 0944679 09496f7` was read line by line against FR-01 to FR-06 and the prompt's precisions. The following were read with it:
  - `SessionStore.path`, `valid_id`, `update`, `append`, `_entry_from_events` and `rebuild_index` (`sessions.py`);
  - `ChatService._act`, `_check_idle`, `_begin`, `entry`, `view`, `open_item`, `open_review` and `_supersede_changed` (`runner.py`);
  - `EventHub.publish` (`events.py`) and `make_middleware` (`security.py`);
  - `approval_stages` (`services/items.py`);
  - `act`, `openSession`, `loadSession` and the `state` handler (`chat.js`).
- **Mutations:** M1 to M9 were applied by script to fresh `git archive` extracts of `ea2c167`. Each replaced text occurred exactly once. The full offline suite ran on each copy, four at a time. Two exploratory mutations, X1 and X2, ran in the same way for the D-01 assessment the request asked for. They are outside the P02.10.1 scope, so they can produce only an info item (§5.0).
- **Probe (remove route):** one temporary test in an extract of `ea2c167` posted eleven hostile ids and one archived session whose file is a symlink to `/api/chat/sessions/{id}/remove`, then compared the files (§6.2). The probe was not committed.
- **Not repeated:** the headless smoke S1 to S4. Its harness is not committed. FR-05 rests on V10, the code reading and report §3.4.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Evidence at `ea2c167` | Status |
|---|---|---|
| FR-01 | `"archived"` is added to `SETTING_KEYS`. `update` records `{type: settings, archived: true}` only when the value differs, and it records `archived: null` and pops the key for `None`. `_entry_from_events` applies the key on rebuild, and drops it for `null`. `list(query, archived)` filters on `(e.get("archived") is True) == bool(archived)` before the query and the existing sort. The session file only gains the settings line (V1). A settings event does not change last use (existing rule, V2) | Met |
| FR-02 | `remove` runs under `_lock` and calls `get` first. It raises `KeyError` for an unknown session and `ValueError("not archived")` for an entry whose `archived` is not `True`. Otherwise it calls `path(id).unlink(missing_ok=True)`, writes the index without the entry (`_write_index`, through `write_atomic`) and returns the id. No other file is touched | Met |
| FR-03 | `_archive_action` returns 404 when `entry()` is `None`, which includes an invalid id. It returns 409 `A reply of this session is running` for `running` or `_acting`. `_check_removable` checks the Project session, then (for remove) not archived, then an open work item through `item_status`, then a pending proposal (`proposals.annotate`), then an open review (`reviews.annotate`, `OPEN`). The messages are verbatim. Restore applies only the 404 and running checks. Each success publishes `state {areas: [chat]}`. `list_sessions` passes `archived` through and omits the Project placeholder when it is true | Met (order: D-03) |
| FR-04 | `archive_session` returns 400 with field `archived` unless the value is a `bool`. `remove_session` returns `{removed: id}`. `list_sessions` passes `query.get("archived") == "1"`. All three use `guarded`, and both POST routes are under the application-wide security middleware (`server.py:214`) | Met |
| FR-05 | `.cact` follows the title and status in `.cbar`. `renderHeadActions` shows no button while `v.reply` is set. It shows Restore and Delete permanently for an archived session, and Archive for a session other than the Project session. Both confirm texts are verbatim, and `window.confirm` precedes `runBusy` and the POST. After archive or remove, `openSession('project')` runs, and `act` calls `loadList()`. Restore uses `busyButton`, then `loadSession` and `act`'s `loadList`. Refusals go to `showComposerError('<Action>: <message>')` through `act`. The `Archived` toggle has `aria-pressed` and adds `archived=1`, the query applies to the list shown, and the server omits Project from the archived list. `app.css` adds only `.cact`, `.cact:empty` and the pressed toggle | Met |
| FR-06 | design-7d400678: the §8.0 sentence (D-05) and the §9.1 sentences are verbatim, the Status line reads `v1.16 to v1.19`, and row 1.19 is as specified. No other design text changed | Met (wording defect: F-01) |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Status |
|---|---|---|
| V1 to V10 pass | All pass at `09496f7` and `ea2c167`. Each covers the scenario the prompt names; V8 also counts the four state events | Met |
| M1 to M9 each fail their tests | All nine were re-run and killed with the failing sets of report §3.3 (§5.0) | Met |
| Smoke S1 to S4 pass | Report §3.4 only; not repeated | Not re-verified |
| No failures beyond the baseline; both checkers 0 errors | 1415 → 1425 passed, 0 failed; 0 errors in both checkers | Met |
| Diff touches only `deliverable.files` and the prompt move | §7.2 | Met |
| Branch pushed, not merged by the session; report §7.0 lists the commits | Report §7.0 lists `f15c641`, `6ef1310` and `2366194`; `09496f7` is the report commit itself. The operator merged with `--no-ff` as CLAUDE.md §4.0 requires when `main` has moved | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Deviations

- **D-01 (async `archive` and `remove`):** justified. `EventHub.publish` calls `asyncio.Queue.put_nowait` for each client and increments `generation`. Neither is thread-safe, and a getter woken from another thread is not woken on the loop. A blocking method that published from its worker thread would therefore be wrong. The async form keeps every blocking part in `asyncio.to_thread`. It publishes on the loop, as `approve` already does after `_act`. The check order and the messages are as specified. Full assessment: §6.1.
- **D-02 (`open_item` reads all entries):** justified. Without it, FR-01 would make `open_item` miss an archived linked session and create a new item session. The sort key (`last_use`, newest first) is the one `list()` uses, so with no archived sessions the result is unchanged. V5 covers the edge case.
- **D-03 (position of the not-archived refusal):** justified. The prompt does not specify a position. Placing it before the work item, proposal and review checks avoids reading the session file for a request that must fail anyway. `SessionStore.remove` re-checks under the lock.
- **D-04 (`loadList` request counter):** justified. It is needed for FR-05's toggle to show the right list, as the first smoke run showed (report §3.4). The counter is also applied to the error path. V10 asserts it.
- **D-05 (§8.0 placement):** justified. §8.0 had no body text, and the sentence is verbatim.
- **D-06 (restore of a session that is not archived):** acceptable. Nothing is written. Returning the entry with a state event is consistent with FR-03's "each success publishes". For the unused Project session it avoids a 500 from `update`'s `KeyError`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own extract of `ea2c167`, and the full offline suite was run on it (1431 tests, 4 skipped).

| Mutation | Change applied | Failed tests | Required | Result |
|---|---|---|---|---|
| M1 | `"archived"` removed from `SETTING_KEYS` | V1, V2 | V2 | Killed |
| M2 | `list()` uses `list(self.entries())` (no archived filter) | V1, V2, V8 | V1 | Killed |
| M3 | the `not archived` check removed from `SessionStore.remove` | V3 | V3 | Killed |
| M4 | the Project refusal removed from `_check_removable` | V4, V8 | V4 | Killed |
| M5 | the open work item `raise` replaced with `pass` | V5 | V5 | Killed |
| M6 | the pending proposal `raise` replaced with `pass` | V6 | V6 | Killed |
| M7 | the running and `_acting` refusal removed from `_archive_action` | V7 | V7 | Killed |
| M8 | the `isinstance(archived, bool)` check removed | V8 | V8 | Killed |
| M9 | `window.confirm` removed from `removeAction` | V10 | V10 | Killed |
| X1 (exploratory) | `self._acting.add(session_id)` removed from `_archive_action` | none | — | Survives (test gap, I-01) |
| X2 (exploratory) | the open review `raise` replaced with `pass` | V6 | — | Killed |

- **Comparison with the report:** the failing sets of M1 to M9 equal those in report §3.3. Only `test_webui_session_archive.py` tests failed in any copy.
- **X1:** V7 sets `_acting` by hand, so it tests the refusal but not that `archive` and `remove` set the mark themselves. A test that holds the worker thread of `remove` and posts a message meanwhile would close the gap.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Items

### 6.1 D-01: async `archive` and `remove`, and the `_acting` mark

- **Sequence (`_archive_action`):**
  1. `entry()` runs in a worker thread (`await`).
  2. On the loop, the `running` and `_acting` check and `_acting.add` run with no `await` between them. No other coroutine can run between the check and the mark, so two archive or remove requests, or an archive request and a reply, cannot both pass. This is the pattern of the existing `_act`.
  3. `work(entry)` runs in a worker thread: the refusals of `_check_removable` and the store write.
  4. `finally` removes the mark, also on a refusal or an error.
  5. The publish runs on the loop, and only on success.
- **What the mark excludes:**
  - `_begin`, through `_check_idle`: a new message, a regenerate, and the reply that `open_review` starts;
  - `_act`: delete, edit, proposal accept and reject, approve;
  - session settings (`runner.py:557–560`).

  A reply cannot therefore append to a session while it is being removed. Such an append would make `SessionStore.append` re-create the session through `create`.
- **Writers the mark does not exclude:**
  - `open_review` records a review in the linked session of a work item without `_check_idle`. It only does so for a stage in the item's `approvals`, and `approval_stages` returns none for a closed item. A session it can write to is linked to an open item, and archive and remove refuse such a session. The residue is a work item that is reopened during the milliseconds between the check and the write. That is not a practical path.
  - `_supersede_changed` (from `view`) only writes to a session with an open review, which archive and remove refuse.
- **Stale entry:** `work` uses the entry read before the mark. If a concurrent archive or restore ends between that read and the mark, restore can return the stale entry as a no-op (D-06 path). No wrong state is persisted:
  - `update` compares with the current entry under the lock;
  - `SessionStore.remove` re-checks `archived` under the lock.
- **Checks outside the store lock:** `_check_removable` reads the session file and the work items without the store lock. With the writers above excluded or refused, no path was found that adds a pending proposal or an open review between the check and the write.
- **Test coverage:** X1 survives (§5.0). The mark is correct in the code, but no test fails if it is removed. This is I-01 (info, test gap).
- **Conclusion:** D-01 is sound and preferable to the prompt's wording. Confidence is high for the single-loop ordering, which is visible in the code. It is medium-high for the absence of a writer race: that rests on code reading, with no concurrency test.

### 6.2 Security of the remove route

- **Middleware:** both POST routes are registered on the application whose only middleware is `security.make_middleware` (`server.py:214`). The middleware checks Host, then the token, cookie and Origin for a POST. V9 covers the token, cookie and Origin for both routes. The Host check is shared by all routes and was not altered.
- **Path construction:** the id comes from `match_info`, which aiohttp has already percent-decoded. Three gates apply in order:
  1. `entry()` returns `None` unless `valid_id` (`^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})$`) matches.
  2. `store.get` must find an index entry with that exact id.
  3. `SessionStore.remove` calls `path()`, which re-validates the id and returns `folder / f"{id}.jsonl"`.

  The only file deleted is `ai/chat/sessions/<id>.jsonl`. The index is rewritten, never deleted.
- **Probe:** each id below was posted to `/api/chat/sessions/{id}/remove` at `ea2c167` with valid security headers.

| Id posted | Status | Files |
|---|---|---|
| `..%2Fvictim`, `%2E%2E%2Fvictim`, `..%2F..%2Fchat%2Fvictim` | 404 | `ai/chat/victim.jsonl` kept |
| `new-0000a0a1%0A`, `project%0A`, `new-0000a0a1%00` | 404 | archived `new-0000a0a1.jsonl` kept |
| `NEW-0000A0A1`, `index`, `index.json`, `new-0000a0a1.jsonl` | 404 | unchanged |
| `new-0000beef` (valid id, file present, no index entry) | 404 | orphan file kept |
| `new-0000a0b1` (archived; its file a symlink to a file outside the project) | 200 | link removed; target kept |

- **Trailing newline:** `valid_id("project\n")` is `True`, because `$` matches before a final newline. The 404 for such ids comes from the index lookup. An id with a newline can enter the index only through a file of that name that someone else has placed in `ai/chat/sessions/`. The pattern is pre-existing (O-02 of this audit).
- **Conclusion:** the constraint holds. The route deletes only `<id>.jsonl` of a valid id under `ai/chat/sessions/`. It deletes only for an archived index entry, and only after the middleware. No finding.

### 6.3 Report Observations O-01, O-02 and O-05

- **Report O-01 (two meanings of "archived" in §9.1):** confirmed, and stronger than stated. The altered bullet now reads "Deleted text leaves the file only when the session is archived. A session can be archived (… its file kept) …". Under the new meaning, deleted text stays in the file of an archived session. It leaves only on permanent delete, or on the FR-13-05 rendering to `ai/workspace/trace/`. Two further problems follow:
  - FR-13-05 is not implemented (no reference in `ai/webui/src/`);
  - the same word may now be read as meeting FR-13-05.

  The contradiction is on a line the change altered, so it is F-01. The text was specified verbatim by the prompt, so the defect lies in the planner's specification, not in the implementation.
- **Report O-02 (open review check without `_supersede_changed`):** confirmed. The prompt precision ("reviews.annotate state open") governs over the change's "as the view annotates them", and the implementation follows the prompt. The effect is conservative: a stale open review refuses the archive, and it never permits one. In the GUI, the header actions are drawn from a view, and `view()` runs `_supersede_changed` first, so the residue is a review that went stale after the view was built. No action is needed.
- **Report O-05 (messages to an archived session):** confirmed, with one correction. In the GUI, the composer of an open archived session is enabled, because `chat.js` uses `archived` only for the header actions and the list. A message can therefore be sent there from the GUI as well as through the API. The session stays archived and hidden from the active list, and a reply can leave a pending proposal in it, which then blocks Delete permanently (V6). No requirement covers this. The planner may decide whether sending should be refused or should restore the session (O-03).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `0944679` | 1415 passed, 4 skipped, 0 failed | not re-run (report: 0 errors, 4 warnings) | not re-run (report: 0 errors) |
| `09496f7` | 1425 passed, 4 skipped, 0 failed | not re-run | not re-run |
| `ea2c167` | 1431 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** `0944679` and `09496f7` match report §3.1. The 10 added tests are V1 to V10. The 4 linter warnings are the pre-existing ones that report §4.0 names.

### 7.2 Commit Scope

`git diff --name-status -M 0944679 09496f7` lists the following:

- `runner.py`, `sessions.py`, `server.py`, `app.css`, `chat.js` and design-7d400678 (M);
- `tests/webui/test_webui_session_archive.py` and the report (A);
- the prompt move (R100).

These are the files in `deliverable.files` and the prompt move.

| Commit | Files | Matches its message |
|---|---|---|
| `f15c641` docs(dev) | design-7d400678 | Yes |
| `6ef1310` feat(webui) | `runner.py`, `sessions.py`, `server.py`, `app.css`, `chat.js` | Yes |
| `2366194` test(webui) | `test_webui_session_archive.py` | Yes |
| `09496f7` docs(dev) | report added, prompt moved | Yes |

The branch history is linear from `0944679`. The merge commit `ea2c167` contributes no change to these files (§2.0).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

### F-01 (low): design §9.1 states that deleted text leaves the file when a session is archived

- **Class:** defect introduced on a line the change altered (FR-06 text); low, documentation, not security-relevant.
- **Evidence:** §6.3. The `delete`/`settings` bullet of §9.1 now holds both "Deleted text leaves the file only when the session is archived" (the FR-13-05 meaning) and "archived … its file kept" (the change-d94195f2 meaning). The next bullet still calls the FR-13-05 rendering "Archive".
- **Impact:** a reader of the design can conclude that an archived session no longer holds deleted text, or that FR-13-05 is met. Code and tests are unaffected.
- **Confidence:** high; the text is quoted from design-7d400678 v1.19.
- **Recommended action:** amend design-7d400678 (a document-only change under the P04.1 exception). Either replace "archived" in the existing sentence and in the FR-13-05 bullet with a distinct term (for example "rendered to the trace"), or reword the sentence to "only when the session is deleted permanently or rendered to the trace (FR-13-05)". Per P02.11 (other low), record it in `dev/task.md` as deferred if it is not done at once.

### I-01 (info): the `_acting` mark of `archive` and `remove` is not tested

- **Evidence:** exploratory mutation X1 survives (§5.0, §6.1). P02.11 classes a surviving mutation as info. This one is outside the P02.10.1 scope and was run at the request.
- **Recommended action:** none required. If `runner.py` changes for another reason, add a test that holds `remove`'s worker thread and checks that a message POST meanwhile gives 409.

No unmet acceptance criterion and no regression was found.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01:** report O-02 is confirmed. The open review check follows the prompt's `reviews.annotate`, without `_supersede_changed`. The effect is conservative and needs no action (§6.3).
- **O-02 (pre-existing):** `sessions.ID_PATTERN` and `UUID_PATTERN` use `$`, which accepts a trailing newline. No route reaches a file with such an id, because the index lookup and the work item lookup fail. `fullmatch` or `\Z` would harden both patterns (§6.2).
- **O-03:** report O-05 is confirmed, with a correction. The GUI composer also sends to an open archived session, which stays archived (§6.3).
- **O-04:** report O-01 is confirmed and raised as F-01.
- **O-05:** the smoke S1 to S4 was not repeated. Its results rest on report §3.4.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-d94195f2"
  title: "Verification audit — change-d94195f2 web GUI session archive, restore and permanent delete"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/sessions.py, ai/webui/src/chat/runner.py, ai/webui/src/server.py, ai/webui/static/chat.js, ai/webui/static/app.css, tests/webui/test_webui_session_archive.py, design-7d400678 v1.19 (0944679..09496f7, merged by ea2c167; change-d94195f2)"
  criteria:
    - "change-d94195f2 rational.requirements FR-01 to FR-06; prompt-d94195f2 precisions, constraints, V1 to V10, M1 to M9 and success criteria"
    - "deviations D-01 to D-06"
    - "mutations M1 to M9 re-run on the full suite"
    - "regressions: full suite at 0944679, 09496f7 and ea2c167; linter.py dev and protocol_checker.py dev at ea2c167"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: D-01 async archive and remove and the _acting mark; security of the remove route; report observations O-01, O-02, O-05"
  exclusions:
    - "Smoke S1 to S4 (not repeated)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: design-7d400678 §9.1 says deleted text leaves the file when a session is archived, which contradicts the new archive state (file kept) in the same bullet"
  info:
    - "I-01: the _acting mark of archive and remove is untested (exploratory mutation X1 survives)"

observations:
  - "O-01: open review check without _supersede_changed follows the prompt; conservative, no action"
  - "O-02: ID_PATTERN and UUID_PATTERN accept a trailing newline ($); not reachable to a file (pre-existing)"
  - "O-03: the GUI composer also sends to an open archived session; the session stays archived"
  - "O-04: report O-01 confirmed and raised as F-01"
  - "O-05: smoke S1 to S4 not repeated"

metrics:
  items_audited: 37
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Close change-d94195f2 after the operator live check in solax-modbus"
  - "Amend design-7d400678 §9.1 wording (F-01), or record F-01 in dev/task.md as deferred (P02.11, other low)"
  - "Decide whether a message to an archived session should be refused or restore it (O-03)"

traceability:
  design_refs:
    - "design-7d400678 v1.19 §8.0, §9.1"
  issue_refs:
    - "issue-d94195f2"
  related_audits:
    - { audit_ref: "audit-fede76db", relationship: "preceding change on chat.js" }

notes: "Suite offline on Linux (Python 3.13.18, venv from the requirements files): 0944679 1415 passed, 4 skipped; 09496f7 1425 passed, 4 skipped; ea2c167 1431 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors at ea2c167. M1 to M9 killed with the report's failing sets. Remove-route probe: 11 hostile ids 404, no file changed; symlinked session file unlinked as a link."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-d94195f2"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **Stop condition (P02.11):** met. There is no unmet acceptance criterion, no regression and no introduced defect of medium severity or higher. F-01 is low and not security-relevant. I-01 is info.
- **Planner actions:**
  - Record this audit in `dev/task.md` against the change-d94195f2 row (R-07 in row `7d400678`).
  - F-01: amend the design-7d400678 §9.1 wording, or record it as `Deferred`.
  - O-03: decide whether a message to an archived session should be refused or should restore the session. No requirement covers it now.
- **Operator check (solax-modbus), before closing the change:**
  - archive, restore and delete permanently a test session, each confirmed by its dialog;
  - the Archived toggle lists only archived sessions, and the search applies to it;
  - Archive is refused for a session with a pending proposal, and not offered for the Project session.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-d94195f2 |

---

Copyright (c) 2026 William Watson. MIT License.
