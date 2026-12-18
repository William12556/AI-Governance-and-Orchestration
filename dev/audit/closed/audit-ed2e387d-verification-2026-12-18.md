# Verification Audit — open_review Refused for an Archived Session, _log_url Residual, Composer Disabled Style (change-ed2e387d)

Created: 2026 December 18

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

- **Subject:** change-ed2e387d, which makes five changes:
  - `open_review` refuses an archived session with 409 (FR-01);
  - `_log_url`'s no-netloc branch keeps the text after the last `@` before it cuts query and fragment (FR-02);
  - `app.css` gains a disabled style for the composer text area and pickers (FR-03);
  - P1 of `test_webui_load_error_log.py` checks every record (FR-04);
  - design-7d400678 v1.22 qualifies the §9.1 archived-session sentence (FR-05).

  The audited claims are in change-ed2e387d v1.1, prompt-ed2e387d (closed) and report-ed2e387d v1.0. The merged code was read and run.
  - Range: `a159634..8e9c1d7`, six commits from `57d0ccb` to `8e9c1d7`, merged into `main` by fast-forward. `main` is now `646e108`, which adds only the operator's live-check checklist (`dev/test/test-7d400678-live-check-five-changes.md`) and is outside this change.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request asked for:
  - FR-01 to FR-05, the suite, both checkers and mutations M1 to M4;
  - deviations D-01 and D-02 and report observations O-01 and O-02;
  - confirmation that, apart from the exceptions in design-7d400678 v1.22 §9.1, no public `ChatService` method now appends to an archived session's file;
  - a further probe of `_log_url` for any no-netloc base_url form that still yields a credential.

  This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-05 are met as written, with the prompt's precisions (§3.1).
  - **Suite:** `a159634` gives 1441 passed and 4 skipped; `646e108` gives 1450 passed and 4 skipped. Both match report §3.1.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings; `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M4 were re-run on the full suite. Each is killed, with exactly the failing sets in report §3.3 (§5.0).
  - **Deviations:** D-01 and D-02 are justified (§4.0).
- **Assessed items:**
  - **Archived-session writers:** confirmed, with one qualification. Outside the §9.1 exceptions, no public method appends to an archived session's file through any ordinary sequence of requests. One interleaving still does: `open_review` concurrent with `archive`, while the item cache is stale. It was reproduced only with a simulated stale cache (§6.1, O-03).
  - **Report O-01 and O-02:** both confirmed by probe (§6.2).
  - **`_log_url` probe:** FR-02 removes the credential from every userinfo form tested (9,420 generated cases, 0 leaks). It also introduces a new leak. When the query or fragment of a no-netloc base_url contains `@`, the text after that `@` is now logged, including any credential parameter that follows it. Under the change-dc05ba17 order, the same input logged no credential (§6.3). This is F-01.
- **Findings:** one, F-01 (low, security-relevant, introduced by FR-02).
- **Recommendation:** the change stop condition (P02.11) is **not met**. P02.11 treats a security-relevant low as medium, and F-01 is an introduced regression. One remediation round is recommended (§8.0, §11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - change-ed2e387d (`rational.requirements` FR-01 to FR-05), prompt-ed2e387d (closed) and report-ed2e387d v1.0;
  - design-7d400678 v1.22 §9.1, and audit-dc05ba17 §6.1, §8.0 and §9.0;
  - `git diff a159634..8e9c1d7` in full;
  - `ChatService` in `ai/webui/src/chat/runner.py`: every public method, `_begin`, `_act`, `_archive_action`, `_check_removable`, `_supersede` and `_supersede_changed`;
  - `SessionStore.create`, `update`, `replace_profile` and `_append_line` in `ai/webui/src/chat/sessions.py`;
  - `items.approval_stages` in `ai/webui/src/services/items.py`;
  - `_log_url` and both live context-window queries in `ai/core/src/providers.py`.
- **Runs:** Linux, Python 3.13.18, dependencies from `ai/engine/requirements.txt` and `ai/webui/requirements.txt`, all offline. Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.
  - The suite was run at `a159634` (baseline, from `git archive`) and at `646e108`.
  - Both checkers were run at `646e108`.
- **Mutations:** M1 to M4 as the prompt specifies. Each was applied to its own `git archive` copy of `646e108`, and the full suite was run there.
- **Probes (scratch copies, not committed):**
  - **P-A, order of refusals:** on an archived item session, POST `/api/reviews` with an unknown uuid, then a stage that needs no approval, then the change stage.
  - **P-B, title rewrite:** the archived item session's index title was set to a stale value, then POST `/api/reviews` was sent. A byte snapshot of the sessions folder was taken before and after.
  - **P-C, concurrency:**
    - `reviews.build_review` was gated on a `threading.Event`, and `ChatService.item_status` was patched to return `{"closed": True}`, which simulates a stale cache;
    - `open_review` was started, `archive(item-…, True)` was awaited while it was blocked, and the gate was then released;
    - `view` was then called on the archived session, with `_stale_reason` patched to `NOT_NEEDED`.
  - **P-D, `_log_url`:**
    - named no-netloc forms: userinfo with `/`, `?`, `#`, `@`, `%40`, `\`, a port and leading space; schemes `http:/` and `http:///`; credentials in query, fragment and `;` parameters; `@` inside the query or fragment;
    - a generated set: userinfo `user:S3<1–3 chars of a/?#:;\%&=. >X9`, with prefixes `""`, `http:`, `http:/`, `http:///` and `u:`, keeping only inputs for which `urlsplit` gives no netloc (9,420 cases);
    - both live queries at DEBUG for the leaking forms;
    - the change-dc05ba17 branch body on the same inputs, for comparison.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `runner.py:1294`: `self._check_writable(entry)` immediately after `entry, _ = self.open_item(uuid)` inside `work()`, before the first `store.visible`. The `RequestError` propagates from `asyncio.to_thread`, so no `record_review`, no `_supersede` and no `start` follow. R1 gives `409 {"error": "The session is archived; restore it first"}`, a byte-identical folder and no provider call. After Restore, R1 gives 201. Probe P-A confirms 409 for the change stage | Met (see O-01, O-02, O-03) |
| FR-02 | `providers.py:186–190`: `s = url.rsplit("@", 1)[-1]`, then `s.split("#", 1)[0].split("?", 1)[0]`, then `return s`. The netloc branch and the `'<url>'` fallback are unchanged. The four prompt examples give `127.0.0.1/v1` (R2). The Q1 and Q2 tests of `test_webui_hardening_archived.py` pass unchanged | Met as specified (introduced leak: F-01) |
| FR-03 | `app.css:151`: `.composer textarea:disabled,.ctool select:disabled{opacity:.65;cursor:not-allowed}`, once, directly after `.composer textarea:focus-visible{…}`. Header comment line added | Met |
| FR-04 | The docstring paragraph is replaced. P1 iterates over `caplog.records` for all four inputs, and the `SCHEMELESS_USERINFO` branch is removed; the constant stays as a parameter value | Met |
| FR-05 | The §9.1 sentence is word for word as in change-ed2e387d FR-05. The Status line adds `2026-12-18 (v1.22)`. The Version History row 1.22 is as in the prompt. No other design text changed (`git diff` of the design: three lines) | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Item | Result |
|---|---|
| R1 (and the edge case) | Pass |
| R2, R3 | Pass |
| R4 | Pass |
| R5 (P1) | Pass, all records for all four inputs |
| M1 to M4 each fail their tests | Yes (§5.0) |
| Full suite no failures beyond baseline; both checkers 0 errors | Yes (§7.1) |
| `git diff` against main touches only `deliverable.files` and the prompt move | Yes (§7.2) |
| Pushed to the session branch, not merged by the session; report §7.0 lists branch, starting commit and hashes | Yes; `8e9c1d7` is given in the session's final message, as report §7.0 says |
| Docstrings and comments name change-ed2e387d and the FR id; module docstring or header paragraph in each changed file | Yes: `runner.py`, `providers.py`, `app.css`, both test files |
| Commit types as the prompt specifies | Yes, plus the D-02 `test(webui)` commit |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Deviations

| Id | Report statement | Assessment |
|---|---|---|
| D-01 | The prompt's edge case (an archived session with an existing open review) is a second test, `test_r1_edge_archived_session_with_open_review` | Justified. The prompt lists the edge case without a test id. A separate test isolates it: it fails under M1 with 200, which shows that the refusal sits ahead of the open-review lookup (report O-04). No scope change |
| D-02 | A fifth implementation commit, `1bf611c`, removes an unneeded `ai/core` link from the R1 fixture; history not rewritten | Justified. `1bf611c` deletes two lines of `tests/webui/test_webui_archived_review.py`, a file in `deliverable.files`. Leaving history unrewritten follows CLAUDE.md §4.0. The final suite run follows the commit, and the audit's run at `646e108` confirms it |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own copy of `646e108`, and the full offline suite was run there. Nothing was committed.

| Id | Mutation | Failing tests (audit run) | Report §3.3 | Result |
|---|---|---|---|---|
| M1 | `_check_writable` call removed from `open_review` | R1, R1 edge (2 failed, 1448 passed) | Same | Killed |
| M2 | `_log_url` no-netloc branch back to the change-dc05ba17 body | R2 ×4, R3 ×2 (6 failed, 1444 passed) | Same | Killed |
| M3 | The CSS rule removed | R4 (1 failed, 1449 passed) | Same | Killed |
| M4 | `SCHEMELESS_USERINFO` branch restored in P1, with `_log_url` as in M2 | R2 ×4, R3 ×2; P1 passes (6 failed, 1444 passed) | Same | Killed, by R2 and R3, not by R5 |

M4 confirms report O-03: P1's four inputs carry no `/`, `?` or `#` in the userinfo, so P1 cannot tell the two orders apart. No test covers an `@` inside a no-netloc query or fragment; F-01 is that gap.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Items

### 6.1 Archived-Session Writers After FR-01

Every public `ChatService` method was checked for a path to `SessionStore.append`, `_append_line` (through `update` or `replace_profile`), `proposals.*`, `reviews.record_review`, `reviews.record_assessment` or `reviews.supersede`.

| Public method (route) | Appends to the session file | Archived session |
|---|---|---|
| `start`, `regenerate` | the message; a settings event for a changed choice; the reply (`_run`) | Refused: `_begin` (`_check_idle` then `_check_writable`) |
| `delete_event`, `edit`, `accept`, `edit_proposal`, `reject`, `approve` | delete, edit, decision, approval and supersede events; the uuid link | Refused: `_act` |
| `settings` | a settings event | Refused: direct `_check_writable` |
| `open_review` | a review event; a supersede event for a changed open review; the reply through `start` | Refused: FR-01, after the 404 and 400 checks (O-01) |
| `archive`, `remove` | archived true or null; file removal | Allowed: §9.1 exception |
| `change_profile` (rename, delete) | a settings event through `replace_profile` | Allowed: §9.1 exception |
| `open_item`, `open_new` | none to an existing file; `create` may rewrite the index title only (O-02) | Not a file append |
| `view` (GET session; also `approve`'s fresh view) | a supersede event through `_supersede_changed`, only when the session holds an open review that no longer stands | See below |
| all others (`models`, `window`, `context_use`, `model_info`, `tool_list`, role and model writes, `list_*`, `profile_listing`) | none; `ai/config.yaml` or nothing | Not applicable |

- **The `view` path:** `view` appends only to a session that holds an open review. That state needs a review recorded after the session was archived, because `_check_removable` refuses to archive a session with an open review. After FR-01, `open_review` is the only writer of review events, and it refuses an archived entry.
- **The remaining interleaving (probe P-C):**
  - `open_review` reads the entry through `open_item` and calls `_check_writable` on that snapshot. It then builds the review (`build_review`, file reads) and records it under `store._lock`. It never registers the session in `_acting`.
  - `archive` checks `running` and `_acting` only, so it can run in that window.
  - `_check_removable` refuses to archive while the item is open according to `item_status`, and `item_status` reads the item cache. `open_review` needs the stage in the fresh `approvals`, which are empty for a closed item. The interleaving therefore also needs a cache that still reports the item as closed after it was reopened.
  - With that stale cache simulated, `archive` returned `archived: true` and the released `open_review` returned 201 with `error: "The session is archived; restore it first"`. The reply was refused by `start`'s `_begin`. The archived session then held one open review.
  - A following `view`, with the review stale, appended one supersede event to the archived file.
- **Conclusion:**
  - Apart from the §9.1 exceptions, no public method appends to an archived session's file through any sequence of non-overlapping requests. The claim holds.
  - The one remaining path needs two overlapping requests and a stale item cache. It was reproduced only with the cache simulated, not with real flows. It is recorded as O-03, not a finding: it is a narrow time-of-check window, not a defect on a line the change altered, and it discloses nothing.
  - Confidence: high for the method table (code reading and the R1 and M1 runs); medium that the interleaving occurs in practice (simulated cache).

### 6.2 Report Observations O-01 and O-02

- **O-01 (404 and 400 before 409): confirmed** by probe P-A on an archived item session:
  - unknown uuid `0000dead` gives `404 work item 0000dead: not found`;
  - stage `issue` gives `400 f0f0f0f1 issue: the stage does not need approval; stages that do: change`;
  - stage `change` gives `409 The session is archived; restore it first`.

  The sessions folder was byte-identical afterwards. The order follows the prompt's precision ("immediately after `open_item`"). It is consistent with `_begin` and `_act`, which also give 404 before 409. Nothing is written on any of the three paths. No action is needed.
- **O-02 (`open_item` may rewrite an archived session's index title): confirmed** by probe P-B:
  - With a stale index title, POST `/api/reviews` gave 409.
  - Of the sessions folder, only `index.json` changed, and the title became `f0f0f0f1 Fix export paging`.
  - The session file was byte-identical, and no event was written.

  `SessionStore.create` stores a differing non-empty title by design (change-6f872f37). A rebuilt index derives the title from events, not from this write. This is not an append to the session file, so it does not contradict §9.1, which concerns requests that write to the session. The design text does not state whether index-only metadata counts as a write. No action is needed. Optionally, `open_item` could skip the title update for an archived entry.

### 6.3 `_log_url` Probe (No-Netloc Forms)

- **Userinfo forms:** no credential in any case tested.
  - The named forms give `127.0.0.1/v1` or `127.0.0.1:8080/v1`. These include `/`, `?`, `#`, an unencoded `@` (`user:pa@ss@…`), `%40`, `\`, a port, a leading space, `http:/` and `http:///`.
  - The generated set gave 0 leaks in 9,420 inputs.
  - The reason is structural: a userinfo credential precedes an `@` by definition, and the branch keeps only the text after the last `@`.
- **Query or fragment holding `@`: credential leaks (F-01).** Here the `@` is not a userinfo delimiter. FR-02 cuts at it first, so the query or fragment text after it survives:

  | Input (base_url or query URL) | change-dc05ba17 body | change-ed2e387d body |
  |---|---|---|
  | `omlx.local/v1?u=a@b&token=s3cret` | `omlx.local/v1` | `b&token=s3cret` |
  | `omlx.local/v1#a@b&token=s3cret` | `omlx.local/v1` | `b&token=s3cret` |
  | `omlx.local/v1?token=s3c@ret` | `omlx.local/v1` | `ret` (part of the token) |
  | `user:s3cret@omlx.local/v1?u=a@b&token=s3cret` | `omlx.local/v1` | `b&token=s3cret` |

  Both live queries log it at DEBUG. For base_url `omlx.local/v1?u=a@b&token=s3cret`, the lines are `querying oMLX admin API: b&token=s3cret/admin/api/models` and `querying Models API: b&token=s3cret/models/m1`. The base_url's query survives into the query URL, because both functions append their path to `base_url` unparsed.
- **Not credentials:**
  - `user:s3cret%40omlx.local/v1` and `user:s3cret＠omlx.local/v1` (U+FF20) have no `@` delimiter, so no client reads a userinfo in them. They are returned whole, as under change-dc05ba17.
  - `omlx.local/v1;token=s3cret` keeps the `;` parameter. `urlsplit` treats it as path, and the netloc branch keeps it too. Both behaviours are pre-existing and outside FR-02.
- **Ambiguity and a minimal fix:**
  - `user:pa?ss@host/v1` (userinfo holding `?`) and `host/v1?u=a@b&token=x` (query holding `@`) have the same shape, `…?…@…`. No single cut order removes the credential under both readings.
  - The safe output is the text that is neither before the last `@` nor after the first `?` or `#`. That text is empty exactly when the first `?` or `#` precedes the last `@`.
  - The minimal fix therefore returns `'<url>'` in that case and keeps the current body otherwise. Checked in the probe, this fix:
    - keeps all four Q1 outputs, and R2's `user:pa/ss@…` and `http:/user:s3cret@…` outputs;
    - gives `'<url>'` for R2's `user:pa?ss@…` and `user:pa#ss@…`, which hold no credential; R2's expectation for those two inputs would change, and the planner would need to permit that;
    - gives `'<url>'` for every leaking input above.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Run | Result |
|---|---|
| Suite at `a159634` (baseline) | 1441 passed, 4 skipped, 0 failed |
| Suite at `646e108` | 1450 passed, 4 skipped, 0 failed (+9: R1 ×2, R2 ×4, R3 ×2, R4) |
| `linter.py dev` at `646e108` | 0 errors, 4 warnings (the same `[yaml]` and `[links]` warnings in three design documents) |
| `protocol_checker.py dev` at `646e108` | 0 errors, 0 warnings |

No test regression. The behavioural regression in F-01 is not covered by any test.

### 7.2 Commit Scope

`git diff --name-only a159634..8e9c1d7` lists:

- `ai/core/src/providers.py`;
- `ai/webui/src/chat/runner.py`;
- `ai/webui/static/app.css`;
- `dev/design/design-7d400678-web-gui.md`;
- `dev/prompt/closed/prompt-ed2e387d-archived-review-log-url-residual.md`, a rename with 0 lines changed;
- `dev/reports/report-ed2e387d-archived-review-log-url-residual.md`;
- `tests/webui/test_webui_archived_review.py`;
- `tests/webui/test_webui_load_error_log.py`.

These are `deliverable.files` plus the prompt move. No governance, template, checker or README file was changed. `646e108` (operator, live-check checklist) follows the change and is outside its scope.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

### F-01 (low, security-relevant): FR-02 logs a query or fragment credential that follows an `@`

- **Class:** a regression introduced on the lines FR-02 altered (`providers.py:186–190`). It is low because the line is DEBUG only, and a base_url without `//` cannot be opened by urllib, so no working configuration has this form. It is security-relevant because a credential reaches a log line. Under P02.11, a security-relevant low is treated as medium.
- **Evidence (§6.3, probe P-D):**
  - `_log_url("omlx.local/v1?u=a@b&token=s3cret")` returns `b&token=s3cret`, where the change-dc05ba17 body returned `omlx.local/v1`.
  - Both live queries log `b&token=s3cret/…` at DEBUG for that base_url.
  - The same happens for a fragment holding `@`, and part of the credential survives when the `@` is inside the credential itself (`?token=s3c@ret` gives `ret`).
- **Impact:**
  - change-fede76db FR-05 states that the log URL has no userinfo, query or fragment, and the change's stated benefit is "no base_url credential in any log line". Both statements are false for these inputs.
  - FR-02 closed the userinfo forms of audit-dc05ba17 O-01 and opened this one. The specification itself causes it: FR-02's text prescribes the cut order. The implementation follows it exactly, so this is no implementation error.
- **Confidence:** high. The probe output was compared with the change-dc05ba17 body on the same inputs.
- **Recommended action (one remediation round, P02.11):**
  - In the no-netloc branch, return `'<url>'` when the first `?` or `#` precedes the last `@`; otherwise keep the current body (§6.3).
  - Add tests covering the four inputs in §6.3 and both live queries for `omlx.local/v1?u=a@b&token=s3cret`.
  - Change R2's expected output for `user:pa?ss@…` and `user:pa#ss@…` to `'<url>'`. This is a permitted change of an existing assertion, which the planner must authorise in the prompt.
  - The fix needs a T06 → T07 → T03 triple (`ai/core/src/providers.py`). It is a small, single-function change.

No unmet acceptance criterion and no test regression was found.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01:** report O-01 is confirmed. An archived session gives 404 or 400 before 409, and nothing is written. The order is consistent with `_begin` and `_act` (§6.2).
- **O-02:** report O-02 is confirmed. `open_item` rewrites only `index.json`'s title of an archived session, and the session file is unchanged. It is not a session-file append (§6.2).
- **O-03 (time-of-check window, not a finding):** `open_review` checks the archived flag on a snapshot and does not register the session in `_acting`. An `archive` request that overlaps it can therefore archive the session before the review is recorded. That needs a stale item cache, because `_check_removable` refuses an open item. Probe P-C reproduced the sequence with the cache simulated. The archived session then held an open review, and `view` appended a supersede event to it (§6.1). A possible hardening: add the session to `_acting` for the duration of `open_review`'s `work()`, or re-check `archived` under `store._lock` before `record_review`, with `archive` performing its check and its update under the same lock.
- **O-04:** report O-03 is confirmed. P1 cannot detect the cut order, so R2 and R3 carry the FR-02 coverage. No test feeds a no-netloc URL whose query or fragment holds `@`, which is why F-01 went undetected.
- **O-05:** FR-03 was checked statically only (R4). The rendered disabled style is left to the combined live check, as the prompt's notes state.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-ed2e387d"
  title: "Verification audit — change-ed2e387d open_review refused for an archived session, _log_url residual, composer disabled style"
  date: "2026-12-18"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/runner.py, ai/core/src/providers.py, ai/webui/static/app.css, tests/webui/test_webui_archived_review.py, tests/webui/test_webui_load_error_log.py, design-7d400678 v1.22 (a159634..8e9c1d7, fast-forward to main; change-ed2e387d)"
  criteria:
    - "change-ed2e387d rational.requirements FR-01 to FR-05; prompt-ed2e387d precisions, constraints, R1 to R5, M1 to M4 and success criteria"
    - "deviations D-01 and D-02; report observations O-01 and O-02"
    - "mutations M1 to M4 re-run on the full suite"
    - "regressions: full suite at a159634 and 646e108; linter.py dev and protocol_checker.py dev at 646e108"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: no public ChatService method appends to an archived session's file apart from the design-7d400678 v1.22 §9.1 exceptions"
    - "requested: _log_url probed for any no-netloc base_url form that still yields a credential"
  exclusions:
    - "Rendered CSS (left to the combined live check)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01 (security-relevant, introduced): FR-02 cuts at the last '@' before '?' and '#', so a no-netloc base_url whose query or fragment holds '@' logs the text after it at DEBUG, including a credential parameter (omlx.local/v1?u=a@b&token=s3cret -> b&token=s3cret; change-dc05ba17 gave omlx.local/v1)"
  info: []

observations:
  - "O-01: report O-01 confirmed; 404 and 400 before 409 on an archived session, nothing written"
  - "O-02: report O-02 confirmed; open_item rewrites only index.json's title of an archived session, the session file unchanged"
  - "O-03: time-of-check window: open_review concurrent with archive, with a stale item cache, records a review in an archived session; view then appends a supersede (reproduced with a simulated cache)"
  - "O-04: report O-03 confirmed; no test feeds a no-netloc URL with '@' in query or fragment"
  - "O-05: FR-03 checked statically only"

metrics:
  items_audited: 24
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "F-01: one remediation round (triple): _log_url returns '<url>' in the no-netloc branch when the first '?' or '#' precedes the last '@'; tests for '@' in query and fragment; R2 expectation for 'user:pa?ss@…' and 'user:pa#ss@…' changed to '<url>' with planner permission"
  - "Close change-ed2e387d after the F-01 remediation, its verification and the combined live check"
  - "O-03: optional hardening of open_review against a concurrent archive, or record it in dev/task.md"

traceability:
  design_refs:
    - "design-7d400678 v1.22 §9.1"
  issue_refs:
    - "issue-ed2e387d"
  related_audits:
    - { audit_ref: "audit-dc05ba17", relationship: "source of FR-01 to FR-04 (F-01, O-01, O-04, O-05)" }

notes: "Suite offline on Linux (Python 3.13.18): a159634 1441 passed, 4 skipped; 646e108 1450 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M4 killed with the report's failing sets. Probes P-A to P-D not committed."

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial verification audit of change-ed2e387d"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **Stop condition (P02.11): not met.**
  - There is no unmet acceptance criterion and no test regression.
  - F-01 is an introduced, security-relevant low defect. P02.11 treats it as medium, so it falls under "no introduced defect of medium severity or higher". Under `dev/README.md` §7.0, it would also block a release while open.
- **Planner actions:**
  - Record this audit in `dev/task.md` against the change-ed2e387d entry.
  - F-01: open the one remediation round (P02.11) with a triple for `_log_url`, as described in §8.0. Its verification audit closes the round. Any finding remaining after that round goes to the task register.
  - O-03: decide whether to harden `open_review` against a concurrent `archive`, or record it as `Deferred`.
  - O-01, O-02, O-04 and O-05: no action needed.
- **Operator check (combined live check, solax-modbus):** the checklist in `dev/test/test-7d400678-live-check-five-changes.md` covers FR-01 and FR-03. Add one DEBUG-log case for F-01 once remediated: base_url `omlx.local/v1?u=a@b&token=<test credential>`, which must leave no credential in the log.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial verification audit of change-ed2e387d |

---

Copyright (c) 2026 William Watson. MIT License.
