# Verification Audit — Start the Project Session of the Web GUI New (change-41d4378e)

Created: 2026 December 30

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Assessment of the Requested Items](#50-assessment-of-the-requested-items)
- [6.0 Mutations, Suite and Checkers](#60-mutations-suite-and-checkers)
- [7.0 Findings](#70-findings)
- [8.0 Observations](#80-observations)
- [9.0 T08 Record](#90-t08-record)
- [10.0 Stop Condition and Release Gate](#100-stop-condition-and-release-gate)
- [11.0 Questions for the Planner](#110-questions-for-the-planner)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-41d4378e, Start new for the Project session of the web GUI (FR-01 to FR-05).
- **State audited:** `origin/main` at `ce907eba2b535d0a8f472331e049a9ca4c63e226`. Commits `3f3d2f5`, `a73f55a`, `fa6ef38`, `e2aabd4`, `83146e0` and `ddab69a`; base `40da48e`; merge `3bfd1f1`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no source code, test or existing document.
- **Verdict:**
  - FR-01 to FR-05 are met.
  - M1 to M10 are killed.
  - Suite, one command: 3235 passed, 5 skipped, 0 failed. Both checkers: 0 errors.
- **Findings:** 2 low and 5 info, none security-relevant. No critical, high or medium finding, and no regression.
  - **F-01 (low, introduced, plan):** a settings request that overlaps Start new fails with 500 `internal server error`, and the setting is lost.
  - **F-02 (low, introduced, plan):** an interruption between the rename and the index write is not repaired by the GUI. The design and the guide do not mention it, and the Project session then keeps its old settings.
- **Stop condition (P02.11): met** (§10.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): met** for this change.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** issue, change, closed prompt and report of 41d4378e; dev/README.md §7.0; governance P02.10 and P02.11; row `41d4378e` of `dev/task.md`.
- **Code read:** the diff `40da48e..ddab69a`; `sessions.py` complete; in `runner.py` every use of the store and of `_acting` and `running`; `status.py`; `security.py`; `activity.py`; the session, header and event parts of `chat.js`; `busy.js`.
- **Environment:** Linux, root; Python 3.13.18 and 3.11.18; Node.js 22.24.0.
- **Mutations:** each in its own clone of `ce907eb`, against the new test file, `test_webui_session_archive.py` and `test_webui_rc1_completion.py` (58 tests); one unmutated clone as control.
- **Probes** (scratch, not committed):
  - the store and the chat service with a second process that ends at a chosen point, and with interleavings forced at a chosen point;
  - the routes through `create_app`, one by one and under parallel load for 25 s;
  - a full file system (tmpfs, 64 KiB);
  - the GUI in headless Chromium with two tabs and a stub provider.
- **Scope:** the additional mutations and the concurrency probes go beyond P02.10.1; the audit request asks for them.
- **Not done:** the suite on macOS (recorded by the planner in `dev/task.md`); Safari; the live check in solax-modbus; a power failure, for which only the end of the process was tested.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 Store | `ai/webui/src/chat/sessions.py:535`. All six steps run under the lock and in the order of the prompt. The earlier bytes are unchanged. The id is checked in the index and in the folder. An error after the rename removes `index.json` and is raised. V1 to V3; M1 to M4 killed | **Met** |
| FR-02 Service | `ai/webui/src/chat/runner.py:571`, through `_archive_action`. The order and the texts of the refusals are as specified. `_check_removable`, `archive` and `remove` are unchanged in the diff. V4 to V7; M5 to M7 killed | **Met** |
| FR-03 Route and activity | `ai/webui/src/server.py:652`; `ai/webui/src/services/activity.py`, `TABLE`. V8, §5.4; M8 killed | **Met** |
| FR-04 Front end | `ai/webui/static/chat.js:787`, `:810`; `chat.start-new` stands after `chat.archive` in the catalogue. V9, §5.5; M9 and M10 killed | **Met** |
| FR-05 Documents | requirements v1.5 (FR-03-03, Status, version row), design v1.34 (header, §5.2, §7.3, §8.0, §9.1, References, version row) and guide v1.8 (§15.0) hold the texts that the prompt asks for | **Met**; F-02 and F-07 concern statements of the plan |
| Commit scope | The six commits touch only the ten files of `deliverable.files` that hold code, documents and tests, the report and the prompt move. No existing test file changed. The merge adds only `report-71a26114`, which was on `main` | **Met** |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-41d4378e | Assessment |
|---|---|
| D-01 Final suite in three parts | **Accept.** The gap is closed: the single command passes at `ce907eb` (§6.0) |
| D-02 Additional test | **Accept** |
| D-03 Guide names the hidden button | **Accept.** It agrees with the header in each state (§5.5) |
| D-04 List item of its own in §9.1 | **Accept** |
| O-01 Baseline failure | **Closed** by `8770985`; the commit is not part of this change |
| O-02 Interruption | **Confirmed**, but incomplete: not only the message count continues (F-02) |
| O-03 UUID as title after a rebuild | **Confirmed**; present behaviour |
| Mutation control of 57 tests | Correct. The mutations ran at `e2aabd4`, before `83146e0` added one test; the control has 58 tests now |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Assessment of the Requested Items

### 5.1 Interruption Between the Rename and the Index Write (a)

A second process ended itself after the rename or after the settings event. The GUI was then started again.

| Check | Ended before the settings event | Ended after the settings event |
|---|---|---|
| Lines lost | None | None |
| Session list | The conversation is in neither list; Project shows its old count and no message | The same |
| Start new | No button; 409 `The Project session is empty` | The same |
| Data tab | Shows the file with `The session is not in the session list` | The same |
| **Next message in the Project session** | **The old count, Custom Parameters, tool rounds and creation time continue** | **The same** |
| After `index.json` is deleted | Listed as **not archived**, `New session <date> <time>` | Listed as archived, `Project <date> <time>` |

| Statement | Assessment |
|---|---|
| Change, risk 1: the index names the old Project entry and the conversation is not listed | Correct |
| Change, risk 1: no message is lost | Correct |
| Change, risk 1: deleting `index.json` with the GUI stopped rebuilds the index | Correct. Not stated: in the first case the conversation comes back as an ordinary session that is not archived |
| Change, risk 1: the window is two small writes | Correct |
| Design §9.1: after a failed step `index.json` is removed and rebuilt at the next read | Correct for an error. The interruption is not mentioned |
| Design §9.1 and guide §15.0: the Project session starts with the defaults | Correct after a complete Start new; not after an interruption |

The GUI does not repair the state by itself: a valid index is never compared with the files (F-02).

A failed step (an error, no interruption) behaves as designed. With a full file system the settings event could not be written, `index.json` was removed, and the next request rebuilt it. The conversation was then listed as not archived (F-03).

### 5.2 Concurrency (b)

**Load test.** Messages, summaries, Start new, settings, views, two list requests and the Dashboard ran in parallel for 25 s, with 20 successful Start new.

- All 14 accepted messages were stored, each exactly once.
- At the end the index agreed with the files, also in the counts.
- The only answers with 5xx were 2 of 128 settings requests (F-01).

| Request at the same time as Start new | Result |
|---|---|
| Message, regenerate, edit, delete, summary | 409 from the start of Start new to its end; a request that came first makes Start new answer 409. No interleaving found |
| Settings | 409 once Start new has begun. **A settings request that has passed its check and is still waiting ends with 500 (F-01)** |
| View | Reads the entry and the events separately, so one answer can hold the old entry without events (F-04) |
| Session list | Reads the index twice, so one answer can hold two Project rows, or none (F-04) |

**The `SessionStore` instances of `status.py`.**

- With `index.json` present they only read. `index.json` is replaced atomically and is present in every step of Start new, so they see the old or the new index and never rebuild. This was checked after the rename, after the settings event and after the index write.
- They rebuild only when `index.json` is missing or invalid: after it was deleted by hand, or after a failed step of Start new. Then two interleavings are possible, both shown with forced timing:
  - The rebuild writes its older result over the index of Start new. The state is that of §5.1.
  - The rebuild fails with `FileNotFoundError`, because the file was renamed after the folder was read. That Dashboard request would fail; the next one works.
- The missing common lock is older than this change. At `40da48e` the same interleaving loses the index entry of a new session. It is therefore an observation (O-01).

### 5.3 Time Between the Check and the Rename (c)

**No gap found.** The check and the rename do not run under one hold of the store lock, but the session is marked in `_acting` for the whole time. Start new was held between the two steps, and eleven other POST requests to the Project session were sent: message, regenerate, delete, edit, summary, accept, reject, edit of a proposal, audit start, archive, and settings. A second Start new was sent as well. Each got 409, and nothing was written. Accept answers 409 because no proposal is pending at that point.

A planner tool that records a proposal runs only inside a reply, and `running` is cleared after the last write of the reply. Reviews are never opened in the Project session.

### 5.4 Route (d)

| Request | Result |
|---|---|
| Without or with a wrong token; token in the query only | 403 |
| With a wrong cookie; without the cookie (V8) | 401 |
| Origin missing, `null`, `https`, another port, foreign | 403 |
| Foreign Host, also with a matching Origin | 403 |
| GET, PUT, DELETE, OPTIONS; path with a trailing slash | 405; 404 |
| Empty body, `null`, a string, invalid UTF-8 | 400 |
| Body with `id`, `session`, `title`, `archived`, `path` and `uuid` | 200; none of the values is in the entry, the file, the folder or the activity text |

No refused request changed a file. The activity middleware reads the body again, but the text of this route uses the answer only. The new path is built from `new_id()` and `path()`, which checks the pattern. No security-relevant finding.

### 5.5 Front End (e)

| State | Header |
|---|---|
| Project session without events | No button |
| Project session, reply running | No button |
| Project session with events, no reply | **Start new** |
| Archived conversation | **Restore**, **Delete permanently** |
| Restored conversation; new session (V9) | **Archive** |

- **Composer:** the typed text stays, in the tab of Start new and in a second tab. The model and profile pickers change to the defaults, as the guide states.
- **Second tab:** it shows the empty session after the state event.
- **Second tab with an open confirmation:** the confirmation applies to the conversation at the time of the click, not to the one shown (F-05).
- **Second tab with an open Chat settings drawer:** the drawer keeps the values of the old session (O-02).
- **Model picker directly before Start new:** the composer shows `Model: internal server error` (F-01).

### 5.6 Guide, Design and Requirements (f)

The three documents describe the behaviour of the code correctly, with two exceptions: the interruption (F-02) and the sentence on the first accepted document (F-07).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| M1 | Settings event without `archived` | 2 | V1, V2 |
| M2 | Settings event without `title` | 2 | V1, V2 |
| M3 | No check for an id in use | 1 | V3 |
| M4 | `index.json` kept after a failed step | 2 | V3 |
| M5 | No check for an empty session | 1 | V4 |
| M6 | `_check_decided` left out | 1 | V4 |
| M7 | Store called without `_archive_action` | 3 | V4, V8 |
| M8 | No entry in the activity `TABLE` | 2 | V8, `test_g3_every_post_route_has_an_entry` |
| M9 | `window.confirm` removed | 2 | V9 |
| M10 | Button also without events | 2 | V9 |
| A1 | Folder not checked for the id | 1 | V3 |
| A2 | Index not checked for the id | 1 | V3 |
| **A3** | **`start_new_project` without the store lock** | **0** | **Survives (F-06)** |
| A4 | No check that the file exists | 1 | V3 |
| **A5** | **`KeyError` of the store not mapped to 409** | **0** | **Survives (F-06)** |
| A6 | Hidden events count as content | 1 | V4 |
| **A7** | **Title in UTC instead of local time** | **0** | **Survives (F-06)** |
| A8 | Old Project entry kept in the index | 2 | V1, V5 |
| A9 | Kind `project` kept | 4 | V1, V2, V6, V7 |
| **A10** | **`except Exception` instead of `BaseException`** | **0** | **Survives (F-06)** |
| A11 | Body not read | 1 | V8 |
| A12 | Session not opened after the request | 2 | V9 |
| A13 | Button while a reply runs | 1 | V9 |
| Control | No mutation | 0 | 58 passed |

M1 to M10 fail the tests that the report names.

| Run at `ce907eb` | Result |
|---|---|
| `python3 -m pytest tests/engine tests/webui tests/core -q`, one process, Python 3.13.18 | 3235 passed, 5 skipped, 0 failed (370 s) |
| The same tests in three parallel processes, Python 3.11.18 | 3234 passed, 5 skipped, 1 failed: `test_6f872f37_t2_reply_off_loop`, a time limit (0.214 s, limit 0.2 s) under the load of the parallel run |
| The file of that test alone, Python 3.11.18, five times | 9 passed each time |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

The total of 3240 tests equals that of the report. Its one failure is gone with `8770985`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Findings

No remediation is drafted. No finding is security-relevant. Origin: *plan* means that the code follows the change and the prompt.

| Id | Severity | Origin | Introduced | Location | Finding |
|---|---|---|---|---|---|
| F-01 | Low | Plan | Yes, `3f3d2f5` | `ai/webui/src/chat/runner.py:873` (`settings`), `:900` | **A settings request that overlaps Start new fails with 500.** `settings()` checks that the session is idle but does not claim it. With a model it then waits for the model list. When Start new completes meanwhile, `update('project')` raises `KeyError`, which `guarded` does not map. Evidence: reproduced over HTTP and in the browser (`Model: internal server error`); 2 of 128 requests in the load test, there without a model. Before the change the Project entry could not disappear; for an ordinary session that is archived and deleted meanwhile, the same 500 exists. Low, because no data is damaged and the operator can set the value again |
| F-02 | Low | Plan | Yes, `3f3d2f5` | `ai/webui/src/chat/sessions.py:535`; design §9.1; guide §15.0 | **The GUI does not repair an interrupted Start new, and the documents do not mention it.** The change accepts the risk and names the repair by hand. It does not say that the Project session keeps its old Custom Parameters, tool rounds and count, or that the conversation can come back as not archived (§5.1). Design and guide are silent, so an operator has no instruction. Low, because no message is lost, the window is two small writes, and the Data tab shows the file |
| F-03 | Info | Plan | Yes, `3f3d2f5` | `sessions.py:535`; `runner.py:571` | **A failure after the rename looks like a complete failure.** The operator sees `Start new: internal server error`, but the conversation has left the Project session. If the settings event was not written, it is listed as `New session <date> <time>` and is not archived. No state event is published, so a second tab keeps the old view until its next load |
| F-04 | Info | Plan | Yes, `3f3d2f5` | `runner.py:372` (`list_sessions`), `:428` (`view`) | **One answer during Start new can be inconsistent.** The list can hold the Project session twice, or not at all; a view can hold the old entry without events. Evidence: 9 of 221 lists and 1 of 124 views under load. The state event reloads both after 300 ms |
| F-05 | Info | Plan | Yes, `3f3d2f5` | `ai/webui/static/chat.js:810`; `server.py:652` | **A confirmation can apply to a conversation that the tab has not shown.** Two tabs; the dialog is open in the second one; Start new and a new message in the first one; then the second dialog is confirmed: the new conversation is archived too. It can be restored, but only as an ordinary session |
| F-06 | Info | Plan | Yes, `a73f55a` | `tests/webui/test_webui_project_session_start_new.py` | **Test gaps:** A3 (store lock), A5 (`KeyError` to 409), A7 (local time of the title) and A10 (`BaseException`) survive. The code is correct in all four |
| F-07 | Info | Plan | Yes, `e2aabd4`, `fa6ef38` | design §9.1; guide §15.0 | **The sentence on the first accepted document is imprecise.** Only an accepted proposal for a *new* work item links the session; a document of an existing item does not. An accepted proposal in the Project session creates a work item as well; only the link is missing there. Both were checked with accepted proposals |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Observations

These create no work by themselves (P02.10.1).

- **O-01:** pre-existing: the `SessionStore` instances of `status.py` do not share the lock of the chat service; a rebuild at the same time as a write can store an older index (§5.2). An index without the Project entry gives a contradiction: the header offers Start new, and the server answers `The Project session is empty`.
- **O-02:** pre-existing: the state event of area `chat` does not refresh an open Chat settings drawer in another tab. After Start new, Save there would store the old value in the new Project session.
- **O-03:** pre-existing: a JSON body nested 100,000 levels deep gives 500 instead of 400 on every route that uses `json_body` (`server.py:423`); it needs the token and the cookie.
- **O-04:** two archived conversations of the same minute have the same title, as the specified format implies.
- **O-05:** pre-existing: `test_6f872f37_t2_reply_off_loop` checks a time limit of 0.2 s and can fail on a loaded machine (§6.0).

[Return to Table of Contents](#table-of-contents)

---

## 9.0 T08 Record

```yaml
audit_info:
  id: "audit-41d4378e"
  title: "Verification audit — change-41d4378e start the Project session of the web GUI new"
  date: "2026-12-30"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main ce907eb; change-41d4378e commits 3f3d2f5 to ddab69a (base 40da48e, merge 3bfd1f1)"
  criteria:
    - "change-41d4378e rational.requirements FR-01 to FR-05; scope.out_of_scope is binding"
    - "prompt-41d4378e V1 to V9, M1 to M10, deliverable.files"
    - "report-41d4378e sections 5.0 and 6.0"
    - "items a to f of the audit request"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope list of change-41d4378e"
    - "The suite on macOS (recorded by the planner)"
    - "Safari and the live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/runner.py:873 settings"
      id: "F-01"
      description: "Not security-relevant, introduced by 3f3d2f5, origin plan: a settings request that overlaps Start new fails with 500 and the setting is lost"
    - location: "ai/webui/src/chat/sessions.py:535 start_new_project; design-7d400678 section 9.1; guide-webui.md section 15.0"
      id: "F-02"
      description: "Not security-relevant, introduced by 3f3d2f5, origin plan: an interruption between the rename and the index write is not repaired and not documented; the Project session keeps its old settings"
  info:
    - location: "ai/webui/src/chat/sessions.py:535; ai/webui/src/chat/runner.py:571"
      id: "F-03"
      description: "Introduced, origin plan: a failure after the rename is shown as an internal server error although the conversation has moved, and it may be listed as not archived"
    - location: "ai/webui/src/chat/runner.py:372 list_sessions, :428 view"
      id: "F-04"
      description: "Introduced, origin plan: a list or a view read during Start new can be inconsistent once"
    - location: "ai/webui/static/chat.js:810 startNewAction; ai/webui/src/server.py:652"
      id: "F-05"
      description: "Introduced, origin plan: a confirmation in a second tab can archive a conversation that this tab has not shown"
    - location: "tests/webui/test_webui_project_session_start_new.py"
      id: "F-06"
      description: "Introduced, origin plan: test gaps, mutations A3, A5, A7 and A10 survive"
    - location: "design-7d400678 section 9.1; guide-webui.md section 15.0"
      id: "F-07"
      description: "Introduced, origin plan: the sentence on the first accepted document of a restored conversation is imprecise"

observations:
  - "O-01 (pre-existing): the SessionStore instances of status.py do not share the lock and can store an older index after a rebuild"
  - "O-02 (pre-existing): an open Chat settings drawer in another tab is not refreshed"
  - "O-03 (pre-existing): a deeply nested JSON body gives 500 on every route that uses json_body"
  - "O-04: two archived conversations of the same minute have the same title"
  - "O-05 (pre-existing): test_6f872f37_t2_reply_off_loop can fail on a loaded machine (time limit)"

metrics:
  items_audited: 5
  findings_total: 7
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 2
    info: 5

recommendations:
  - "F-01: record in dev/task.md as deferred (P02.11)"
  - "F-02 and F-07: correct design section 9.1 and guide section 15.0; record the repair by the GUI as deferred"
  - "F-03 to F-06: no action required; F-03 and F-06 with the next change of this code"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-41d4378e"
  related_audits:
    - audit_ref: "audit-d94195f2"
      relationship: "archive, restore and permanent delete of sessions"

notes: "Linux; the suite as one command with Python 3.13.18: 3235 passed, 5 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M10 killed; of 13 further mutations 9 killed. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-30"
    changes: ["Initial verification audit of change-41d4378e"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Stop Condition and Release Gate

| Question | change-41d4378e |
|---|---|
| Unmet acceptance criterion? | No. The change accepts the risk behind F-02 |
| Regression? | No |
| Introduced defect of medium severity or higher? | No; F-01 and F-02 are low, the others info |
| **Stop condition (P02.11)** | **Met** |

The change needs no remediation round. It can close after the propagation to solax-modbus and the operator live check, which the change names as further steps.

**Release gate, dev/README.md §7.0 item 2, findings part: met** for this change. No critical, high or medium finding and no security-relevant low finding is open. Both checkers report 0 errors. The suite on macOS is recorded in `dev/task.md`: 3239 passed, and one setup error that passed when it was repeated.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Questions for the Planner

- **Q-01: What happens with F-01 and F-02?**
  - Option A: defer the code of both to `dev/task.md`; add to design §9.1 and guide §15.0 how an interrupted Start new shows itself and how it is repaired.
  - Option B: use the one remediation round now. F-01: `settings()` claims the session, or a missing session gives 409. F-02: `start_new_project` or the reading of the index detects a Project entry without a file.
  - Option C: defer both without a change of the documents.
  - Recommendation: option A. Both are rare and lose no message, but at present only the change record names the repair.
  - Reading used: both are low and hold neither the change nor the release open.
- **Q-02: Is the behaviour of F-05 accepted?**
  - Option A: accept it; the conversation is kept and can be opened.
  - Option B: the request names the last event that the tab shows, and the server answers 409 when it differs. This changes the rule that the route uses nothing from the body.
  - Recommendation: option A.
  - Reading used: accepted; info.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-30 | Initial verification audit of change-41d4378e |

---

Copyright (c) 2026 William Watson. MIT License.
