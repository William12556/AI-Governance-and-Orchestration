# Verification Audit — Chat Providers Off the Loop, Item Title and Paired Tool Calls (change-6f872f37)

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

- **Subject:** change-6f872f37, the remediation round (P02.11) of change-e534ddb0 for audit-e534ddb0 F-01, O-02 and O-03. The claims audited are issue-6f872f37 v1.0, change-6f872f37 v1.0, prompt-6f872f37 (closed) and report-6f872f37 v1.0.
  - Implementation commits: `91544db` (fix(webui)), `78dd839` (test) and `cd0ebc9` (test). The report and prompt move are in `1b2b013`.
  - Range requested: `8f68b2b..1b2b013`. `8f68b2b` is the planner commit that added the triple; it is the base named in report §7.0.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-04 are implemented. T1 to T6 are present and pass (§3.0).
  - **FR-01:** the only two calls of `Providers.provider` in `ai/webui/src` now run through `asyncio.to_thread`. A probe repeating audit-e534ddb0 P5 (a 2 s synchronous factory, `GET /api/chat/models`) measured 2.003 s of loop lag at `8f68b2b` and 0.012 s at `1b2b013` (§3.2).
  - **FR-02:** a failing factory called through two replies is called once at `1b2b013` and twice at `8f68b2b`; both replies end with the same error text (§3.2).
  - **FR-03:** through the routes, an item session whose index was rebuilt regains `<uuid> <title>` on the next open; a further open does not write `index.json` (§3.3).
  - **FR-04:** through the runner, an interrupted session gets the placeholder result in the request; the session file keeps its bytes and gains no placeholder (§3.4).
  - **Mutations:** M1 to M5 were re-run against the full offline suite. Each was killed by its named test only (§4.0).
  - **Suite:** `8f68b2b` 1125 passed, 4 skipped; `1b2b013` 1131 passed, 4 skipped, under Python 3.13.18 and 3.11.18. Both checkers on `dev/` are unchanged: 0 errors, the same 4 linter warnings (§5.1).
  - **Commit scope:** the paths are limited to `deliverable.files` and the prompt move. No existing test line was changed (§5.2).
  - **Findings:** none.
- **Recommendation:** change-6f872f37 meets the change stop condition (P02.11). Close it, and close change-e534ddb0 with it, since audit-e534ddb0 F-01 is remediated (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/inspiring-johnson-g3y8bu` was at `1b2b013` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.10 and P02.11;
  - the four claim documents;
  - audit-e534ddb0 §2.0 (probe P5), §6.4 F-01 and §7.0 O-02, O-03;
  - the `dev/task.md` row `7d400678`;
  - audit-e534ddb0 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0, Linux. A second environment with Python 3.11.18 was built in a virtual environment in the session scratchpad.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `1b2b013` (the checkout, under 3.13 and 3.11) and in a detached worktree at `8f68b2b`. `linter.py dev` and `protocol_checker.py dev` were run at both. T1 and T2 were run five more times at `1b2b013` to check that the lag tests are stable.
- **Code review:** `git diff 8f68b2b 1b2b013` was read line by line against FR-01 to FR-04, together with the call sites it depends on: `ChatService._run`, `_model`, `open_item`, `open_new`, `context_use`, the chat routes in `server.py`, `SessionStore._put` and `_write_index`, and `context.to_openai` and `summary_line`.
- **Mutations:** each of M1 to M5 was applied to its own detached worktree at `1b2b013`, and the full offline suite was run on each, five in parallel. The worktrees were then removed (§4.0).
- **Probes** (one pytest module in a scratch worktree, not committed). All of them exercise lines the change altered. P1, P2 and P4 were also run at `8f68b2b` for contrast:
  - P1: `GET /api/chat/models` with a factory that sleeps 2 s synchronously; largest loop tick gap (audit-e534ddb0 P5 repeated).
  - P2: the model list fetched, then the instance cache emptied and a factory installed that sleeps 0.5 s and raises `ConfigError`; two replies posted one after the other. Counts the factory calls and reads the error events.
  - P3: a project session file holding a user message, an assistant message with tool calls `c1` and `c2`, and a result for `c1` only; a message posted through the route. Reads the request the stub provider received and compares the session file.
  - P4: `POST /api/chat/sessions {kind: item}` for a work item, `index.json` deleted, the list read, the same POST twice more; reads the titles and the index mtime.
- **Scope limits (P02.10.1):** no exploratory mutation was made, and no code the change did not alter was probed.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `1b2b013` | Result |
|---|---|---|---|
| FR-01 | No call of `Providers.provider` on the loop: `_list` and `_run` through `asyncio.to_thread`; every other call found and moved; construction serialised by a `threading.Lock`; comment | `binding.py:225`, `runner.py:258`. A grep of `ai/webui/src` for `.provider(` finds only these two calls. `_build_lock` (`binding.py:137`) guards the instance and failure caches and the factory call (`:166`). Both sites carry the change-6f872f37 comment. T1, T2, M1, M2, P1 | Met |
| FR-02 | `ConfigError` recorded as (fingerprint, text, clock time); raised again without the factory for `FAILURE_TTL` (60) while the fingerprint is unchanged; cleared by a changed fingerprint, expiry or `invalidate()`; success cached as before; other exceptions not cached | `FAILURE_TTL = 60.0` (`binding.py:41`); `provider()` `:166-181`; `invalidate()` clears `_failures` under the lock (`:187-190`). Only `except ConfigError` records a failure. T3, M3, P2 | Met |
| FR-03 | `create(id, title=t)` on an existing entry with a different non-empty title stores it via `_put` under the lock and returns (updated entry, False); otherwise unchanged and no index write; comment | `sessions.py:214-216`, inside `with self._lock`. `_put` writes through `write_atomic` only. T4 (write_atomic spy), M4, P4 | Met |
| FR-04 | Placeholder tool message for each call id without a result among the directly following tool messages, after the existing results; request only; the reduction loop treats it as a stored result; comment | `_paired` (`context.py:168-197`) is applied in `build()` (`:209`). The placeholder event has role `tool`, so the existing skip at `:226` cuts it with its call. `build()` writes nothing. T5, T6, M5, P3 | Met |

### 3.2 F-01 Remediated: Loop Lag and Failure Cache

| Probe | `8f68b2b` (before) | `1b2b013` (after) |
|---|---|---|
| P1: 2 s synchronous factory, `GET /api/chat/models`, largest tick gap | 2.003 s | 0.012 s |
| P2: failing 0.5 s factory, two replies: factory calls | 2 | 1 |
| P2: largest tick gap per reply | 0.503 s, 0.503 s | 0.096 s, 0.032 s |
| P2: error events | two, same text | two, same text: `ConfigError: provider 'local': Keychain item not found` |

- The 0.096 s gap of the first P2 reply at `1b2b013` is below T2's limit of 0.2 s, and the second reply, which uses the failure cache, shows 0.032 s.
- The remembered error is the text of the original `ConfigError`, which `_list` and `_run` already exposed before the change, so no new text reaches the GUI. The redaction path in `_run` is unchanged.
- `Providers.models()` holds its `asyncio.Lock` across the threaded build, so the model list is still built once at a time; other routes are served meanwhile (P1).
- T1 and T2 passed in five further runs each. The report's measured gaps (0.010–0.011 s, 0.065–0.071 s) agree with the probes.

### 3.3 O-02 Remediated: Item Title

- P4 at `1b2b013`: the first open returned 201 with `bbbbbbb2 Beta title`. After `index.json` was deleted, the list showed `bbbbbbb2`. The next open returned 200 with `bbbbbbb2 Beta title`. A further open left the `index.json` mtime unchanged.
- P4 at `8f68b2b`: the same sequence returned `bbbbbbb2` on the reopen, which is O-02.
- `open_item` runs in a thread (`server.py:298`), so the added index write does not run on the loop.

### 3.4 O-03 Remediated: Paired Tool Calls

- P3 at `1b2b013`: the request the stub provider received had the roles `system, system, user, assistant, tool c1, tool c2, user`. The session file still began with its original bytes, and `MISSING_RESULT` did not occur in it after the reply.
- P3 at `8f68b2b`: the request was `system, system, user, assistant, tool c1, user`, with `c2` unpaired.
- `_paired` looks only at the tool messages that directly follow the assistant message, as FR-04 asks. Non-message events are dropped by `to_openai` before `_paired`, so an error event between a call and its results does not separate them.
- The runner appends the assistant message and then each tool result before the next `build()`, so a running reply never receives a placeholder for its own calls. A context estimate taken while a tool runs counts the placeholder; this affects the estimate only.

### 3.5 Test Cases

| Test | Test function | Result |
|---|---|---|
| T1 | `test_webui_chat_routes.py::test_6f872f37_t1_models_off_loop` | Present, pass |
| T2 | `test_webui_chat_routes.py::test_6f872f37_t2_reply_off_loop` | Present, pass |
| T3 | `test_webui_chat_services.py::test_6f872f37_t3_failed_construction_remembered` | Present, pass |
| T4 | `test_webui_chat_services.py::test_6f872f37_t4_item_title_restored` | Present, pass |
| T5 | `test_webui_chat_services.py::test_6f872f37_t5_placeholder_for_unpaired_call` | Present, pass |
| T6 | `test_webui_chat_services.py::test_6f872f37_t6_placeholder_cut_with_its_call` | Present, pass |

- T1 and T2 measure the largest tick gap of a 10 ms task against a 0.5 s blocking factory, as the prompt's edge case asks. `LoopLag` also counts the gap up to exit (`cd0ebc9`); without it, M1 survived in the implementing session's first run (report §3.0).
- T2 changes the provider configuration after the model list is cached, so the build happens in `_run` and not in `_list`. M2 confirms that T2 detects a build on the loop in `_run`.
- T3 covers every FR-02 case: one factory call within the TTL with the same text, expiry, a configuration change, `invalidate()`, a `RuntimeError` not cached, and a successful factory called once.
- T4 checks both halves of FR-03, the restore and the absence of an index write, with a `write_atomic` spy.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `1b2b013`. The full offline suite was run on each, five worktrees in parallel.

| Mutation | Change applied | Result | Failing test | Report §3.0 |
|---|---|---|---|---|
| M1 | `binding.py:225` `await asyncio.to_thread(self.provider, name, config)` → `self.provider(name, config)` | 1 failed, 1130 passed | `test_6f872f37_t1_models_off_loop` | same |
| M2 | `runner.py:258` `await asyncio.to_thread(self.providers.provider, …)` → `self.providers.provider(provider_name, config)` | 1 failed, 1130 passed | `test_6f872f37_t2_reply_off_loop` | same |
| M3 | `binding.py:172` failure-cache condition → `if False:` | 1 failed, 1130 passed | `test_6f872f37_t3_failed_construction_remembered` | same |
| M4 | `sessions.py:214` `if title and existing.get("title") != title:` → `if False:` | 1 failed, 1130 passed | `test_6f872f37_t4_item_title_restored` | same |
| M5 | `context.py:209` `_paired(…)` removed | 1 failed, 1130 passed | `test_6f872f37_t5_placeholder_for_unpaired_call` | same |

All five mutations are killed by their named tests, and each is the only failure. No mutation survives.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `8f68b2b` (baseline) | 1125 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `1b2b013` (after), Python 3.13.18 | 1131 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `1b2b013` (after), Python 3.11.18 | 1131 passed, 4 skipped | — | — |

- The six added cases match report §3.0. The four linter warnings are identical at both commits (diff of the warning lines is empty).
- The checkers were run at `ai/engine/src/`, as CLAUDE.md §2.0 names. The prompt's validation names `ai/governance/software-engineering/linter.py` and `protocol_checker.py`, which do not exist; report §5.0 records this deviation correctly.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `91544db` fix(webui) | `ai/webui/src/chat/binding.py`, `runner.py`, `sessions.py`, `context.py` |
| `78dd839` test | `tests/webui/chat_support.py`, `test_webui_chat_services.py`, `test_webui_chat_routes.py` |
| `cd0ebc9` test | `tests/webui/chat_support.py` (`LoopLag` counts the gap up to exit) |
| `1b2b013` docs(dev) | `dev/reports/report-6f872f37-chat-provider-off-loop.md` (new); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff 8f68b2b 1b2b013` touches 9 paths, all in `deliverable.files` or the prompt move.
- The three test files have 0 deleted lines (`git diff --numstat`), so no existing assertion was changed.
- The commit types follow `deliverable.format_requirements`.
- No forbidden file was touched: `ai/core/`, the front end, `server.py`, the engine, governance, the issue and change documents, `dev/task.md`.
- `8f68b2b` is an ancestor of `1b2b013`, and `1b2b013` is `origin/main` and the head of `origin/claude/prompt-6f872f37-chat-provider-t9zzf9`: the branch was pushed and merged fast-forward.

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

None.

### 6.5 Info

None.

**Considered and not a finding**

- **`invalidate()` takes the build lock:** it waits for a construction in progress, up to the 10 s Keychain timeout. It has no caller in `ai/webui/src`; only T3 calls it. Recorded as O-02.
- **One lock for all providers:** a slow construction of one provider delays a construction of another, in a worker thread, not on the loop. Report §6.0 records this. FR-01 asks for "a threading.Lock in Providers".
- **Threads waiting on the lock occupy the default executor:** `_list` builds providers one after another, and a reply builds one provider, so the number of waiting threads is bounded by the concurrent replies plus one.
- **The failure cache keeps the text only:** the re-raised `ConfigError` has no `__cause__`. Neither caller uses the cause; they show `str(e)` or `type: text`.
- **A failed Keychain lookup is remembered for 60 s:** after the operator unlocks the Keychain, the next reply can fail for up to `FAILURE_TTL`. This is FR-02 as specified; the model list is cached for the same 60 s already.
- **The clock is read on a failed construction:** report §6.0 notes that an iterator-backed test clock could be exhausted. No test does this, and the default clock is `time.monotonic`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** the title is restored only through `ChatService.open_item`, which only `POST /api/chat/sessions {kind: item}` reaches. `static/chat.js` posts only `kind: new` in 2b1, so in the GUI a rebuilt index shows the uuid until the 2b2 control that opens a work item's session exists (`dev/task.md` row `7d400678`).
- **O-02:** `Providers.invalidate()` acquires `_build_lock`; a future caller on the event loop would block it while a construction runs. It has no production caller today.
- **O-03:** M5 is killed by T5 only; T6 passes without placeholders, as report §3.0 states.
- **O-04:** report §7.0 lists the report commit as "(the commit adding this report)"; its hash is `1b2b013`.
- **O-05:** audit-e534ddb0 O-05 (no Python 3.11 run) is answered for the chat code: the full suite passes under Python 3.11.18 at `1b2b013`.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-6f872f37"
  title: "Verification audit — change-6f872f37 chat providers off the event loop, item session title and paired tool calls (remediation of change-e534ddb0)"
  date: "2026-12-07"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/chat/binding.py, runner.py, sessions.py, context.py, tests/webui/chat_support.py, test_webui_chat_services.py, test_webui_chat_routes.py (8f68b2b..1b2b013; change-6f872f37)"
  criteria:
    - "prompt-6f872f37 FR-01 to FR-04, test cases T1 to T6 and success criteria"
    - "audit-e534ddb0 F-01 remediated: no provider construction on the event loop; failed construction remembered"
    - "audit-e534ddb0 O-02 and O-03 remediated: item title restored; every tool call paired in the request; session files unchanged"
    - "mutations M1 to M5 against the full offline suite"
    - "regressions: full suite at 8f68b2b and 1b2b013; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by 8f68b2b..1b2b013"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Work item 2b2 points already in dev/task.md"
    - "Planner commit 8f68b2b (the triple) except as the base"
    - "Operator check with a Keychain-backed provider on macOS; here stub factories on Linux only"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: the title is restored only through open_item (POST /api/chat/sessions kind item); chat.js posts only kind new in 2b1, so the GUI shows the uuid after a rebuild until the 2b2 session control exists"
  - "O-02: Providers.invalidate() acquires _build_lock; no production caller today, but a caller on the loop would wait for a construction in progress"
  - "O-03: M5 is killed by T5 only; T6 passes without placeholders (report §3.0)"
  - "O-04: report §7.0 names the report commit without its hash; it is 1b2b013"
  - "O-05: full suite passes under Python 3.11.18 at 1b2b013 (answers audit-e534ddb0 O-05 for the chat code)"

metrics:
  items_audited: 9
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-6f872f37 with issue-6f872f37, prompt-6f872f37 (already closed), report-6f872f37 and this audit: FR-01 to FR-04 met, M1 to M5 killed, no regression, no introduced defect"
  - "Close change-e534ddb0 with issue-e534ddb0, report-e534ddb0, audit-e534ddb0 and this audit: audit-e534ddb0 F-01 is remediated, so FR-09 of change-e534ddb0 is fully met"
  - "Update dev/task.md row 7d400678: 2b1 verified (audit-e534ddb0, audit-6f872f37)"

traceability:
  design_refs:
    - "design-7d400678 §5.2"
    - "requirements-7d400678 FR-03"
  issue_refs:
    - "issue-6f872f37"
    - "issue-e534ddb0"
  related_audits:
    - { audit_ref: "audit-e534ddb0", relationship: "verification" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.65.0, mcp 1.30.0): 8f68b2b 1125 passed, 4 skipped; 1b2b013 1131 passed, 4 skipped; Python 3.11.18 at 1b2b013 1131 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors, 0 warnings, both unchanged. M1 to M5 each killed by its named test only. Probes: 2 s synchronous factory gave 2.003 s loop lag at 8f68b2b and 0.012 s at 1b2b013; failing factory called once over two replies (twice at 8f68b2b); item title restored through the route after an index rebuild, with no index write on a further open; placeholder for an unpaired call in the request through the runner, session file prefix unchanged and without the placeholder."

version_history:
  - version: "1.0"
    date: "2026-12-07"
    changes: ["Initial verification audit of change-6f872f37"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-6f872f37:**
  - Every acceptance criterion and success criterion is met.
  - M1 to M5 are killed, and there is no regression.
  - No defect was introduced. The change stop condition is met.
- **P02.11 for change-e534ddb0:** its one remediation round is complete. audit-e534ddb0 F-01 is remediated, so the part of FR-09 it recorded is now met. O-02 and O-03 are also remediated.
- **Planner actions:**
  - Close change-6f872f37 with issue-6f872f37, report-6f872f37 and this audit.
  - Close change-e534ddb0 with issue-e534ddb0, report-e534ddb0, audit-e534ddb0 and this audit.
  - Update `dev/task.md` row `7d400678` (2b1 "verification audit pending").
- **Operator check:** as change-6f872f37 `deployment_notes` states: in GTach, open the chat model list with the Keychain-backed provider and a locked Keychain; the GUI should stay responsive.
- **Observations:** the observations in §7.0 create no work. O-01 is covered by the 2b2 session control already in the task register.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial verification audit of change-6f872f37 |

---

Copyright (c) 2026 William Watson. MIT License.
